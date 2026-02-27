import json
import random
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Device, DeviceHistory, AlertRule, AlertRecord, DeviceType, DeviceStatus, ImageRecognition
from .serializers import (
    DeviceSerializer, DeviceCreateSerializer, DeviceHistorySerializer,
    AlertRuleSerializer, AlertRecordSerializer, DeviceStatsSerializer,
    ImageRecognitionSerializer
)


def _check_and_create_alerts(device_name, device_type, value):
    """检查告警规则并创建告警记录"""
    from iotapp.models import Device, AlertRecord
    
    device = Device.objects.filter(name=device_name).first()
    if not device:
        return
    
    if not device.alert_enabled:
        return
    
    has_triggered = False
    msg = None
    
    if device.threshold_max is not None and value > device.threshold_max:
        msg = f'{device_name} 超过上限 {device.threshold_max}（当前 {value}）'
        has_triggered = True
    elif device.threshold_min is not None and value < device.threshold_min:
        msg = f'{device_name} 低于下限 {device.threshold_min}（当前 {value}）'
        has_triggered = True
    
    if has_triggered and msg:
        if not AlertRecord.objects.filter(device_name=device_name, resolved=False).exists():
            AlertRecord.objects.create(
                device_name=device_name,
                device_type=device_type,
                value=value,
                message=msg,
            )


def _simulate_device(device):
    """模拟设备数据更新"""
    if device.device_type == DeviceType.TEMPERATURE:
        if device.status == DeviceStatus.WORK:
            new_val = device.value + random.uniform(-0.5, 0.5)
            device.value = round(new_val, 2)
            device.save()
        DeviceHistory.objects.create(device=device, value=device.value, device_type=device.device_type)
        _check_and_create_alerts(device.name, device.device_type, device.value)
        
    elif device.device_type == DeviceType.HUMIDITY:
        if device.status == DeviceStatus.WORK:
            new_val = device.value + random.uniform(-2, 2)
            device.value = round(max(0, min(100, new_val)), 1)
            device.save()
        DeviceHistory.objects.create(device=device, value=device.value, device_type=device.device_type)
        _check_and_create_alerts(device.name, device.device_type, device.value)
        
    elif device.device_type == DeviceType.LIGHT:
        DeviceHistory.objects.create(
            device=device, 
            value=1 if device.status == DeviceStatus.ON else 0,
            device_type=device.device_type
        )


@login_required
def home(request):
    """首页 - 显示设备统计"""
    stats = {
        'total': Device.objects.count(),
        'online': Device.objects.filter(status__in=[DeviceStatus.WORK, DeviceStatus.ON]).count(),
        'offline': Device.objects.filter(status=DeviceStatus.STOP).count(),
        'alerts': AlertRecord.objects.filter(resolved=False).count(),
    }
    return render(request, 'home.html', {
        'active_nav': 'home',
        'stats': stats
    })


@login_required
def devices(request):
    """设备列表页"""
    return render(request, 'devices.html', {'active_nav': 'devices'})


@login_required
def alerts_page(request):
    """告警页面"""
    return render(request, 'alerts_page.html', {'active_nav': 'alerts'})


@login_required
def device_types_page(request):
    """设备类型页面"""
    return render(request, 'device_types.html', {'active_nav': 'device_types'})


@login_required
def user_page(request):
    """用户页面"""
    return render(request, 'user_page.html', {'active_nav': 'user'})


@login_required
def update_and_get_status(request):
    """更新并获取所有设备状态"""
    simulate_type = request.GET.get('simulate_type', '')
    
    devices = Device.objects.all()
    for device in devices:
        if not simulate_type or simulate_type == device.device_type:
            _simulate_device(device)
    
    devices = Device.objects.all()
    data = {
        'devices': DeviceSerializer(devices, many=True).data,
    }
    return JsonResponse(data)


@login_required
@require_http_methods(['POST'])
def add_device(request):
    """添加设备"""
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    dev_type = body.get('device_type', '')
    name = (body.get('name') or '').strip()
    
    if not dev_type:
        return JsonResponse({'ok': False, 'msg': '请选择设备类型'}, status=400)
    if not name:
        return JsonResponse({'ok': False, 'msg': '请输入设备名称'}, status=400)
    if Device.objects.filter(name=name).exists():
        return JsonResponse({'ok': False, 'msg': '设备名称已存在'}, status=400)
    
    default_values = {
        DeviceType.TEMPERATURE: {'status': DeviceStatus.WORK, 'value': 25.0},
        DeviceType.HUMIDITY: {'status': DeviceStatus.WORK, 'value': 50.0},
        DeviceType.LIGHT: {'status': DeviceStatus.OFF, 'value': 0},
    }
    
    defaults = default_values.get(dev_type, {'status': DeviceStatus.WORK, 'value': 0})
    Device.objects.create(
        name=name,
        device_type=dev_type,
        status=defaults['status'],
        value=defaults['value'],
        location=body.get('location', ''),
        description=body.get('description', ''),
    )
    return JsonResponse({'ok': True, 'msg': '添加成功'})


@login_required
@require_http_methods(['POST'])
def delete_device(request):
    """删除设备"""
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    dev_id = body.get('id')
    if not dev_id:
        return JsonResponse({'ok': False, 'msg': '参数错误'}, status=400)
    
    Device.objects.filter(id=dev_id).delete()
    return JsonResponse({'ok': True, 'msg': '删除成功'})


@login_required
@require_http_methods(['POST'])
def device_control(request):
    """控制设备开关"""
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    device_id = body.get('device_id')
    command = body.get('command')
    
    if not device_id or not command:
        return JsonResponse({'ok': False, 'msg': '参数错误'}, status=400)
    
    device = Device.objects.filter(id=device_id).first()
    if not device:
        return JsonResponse({'ok': False, 'msg': '设备不存在'}, status=404)
    
    if command == 'on':
        device.status = 'on'
        device.value = 1
    elif command == 'off':
        device.status = 'off'
        device.value = 0
    else:
        return JsonResponse({'ok': False, 'msg': '无效指令'}, status=400)
    
    device.save()
    
    # 通过 MQTT 发送控制指令
    try:
        from iotapp.mqtt_service import mqtt_control_device
        mqtt_control_device(device.name, command)
    except Exception as e:
        print(f'MQTT控制失败: {e}')
    
    return JsonResponse({'ok': True, 'msg': f'设备已{device.get_status_display()}'})


@login_required
@require_http_methods(['POST'])
def update_device(request):
    """更新设备"""
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    dev_id = body.get('id')
    new_name = (body.get('name') or '').strip()
    new_status = (body.get('status') or '').strip()
    new_value = body.get('value')
    new_location = body.get('location', '')
    
    if not dev_id:
        return JsonResponse({'ok': False, 'msg': '参数错误'}, status=400)
    
    device = Device.objects.filter(id=dev_id).first()
    if not device:
        return JsonResponse({'ok': False, 'msg': '设备不存在'}, status=404)
    
    if new_name and new_name != device.name:
        if Device.objects.filter(name=new_name).exclude(id=dev_id).exists():
            return JsonResponse({'ok': False, 'msg': '设备名称已存在'}, status=400)
        device.name = new_name
    
    if new_status:
        device.status = new_status
        if device.device_type == DeviceType.LIGHT:
            device.value = 1 if new_status == DeviceStatus.ON else 0
    
    if new_value is not None:
        device.value = float(new_value)
    
    if new_location is not None:
        device.location = new_location
    
    if 'threshold_min' in body:
        device.threshold_min = body['threshold_min']
    if 'threshold_max' in body:
        device.threshold_max = body['threshold_max']
    if 'alert_enabled' in body:
        device.alert_enabled = body['alert_enabled']
    
    device.save()
    return JsonResponse({'ok': True, 'msg': '更新成功'})


@login_required
def device_history(request, device_id):
    """获取设备历史数据"""
    device = get_object_or_404(Device, id=device_id)
    range_param = request.GET.get('range', '1h')
    
    now = timezone.now()
    if range_param == '24h':
        start = now - timedelta(hours=24)
    else:
        start = now - timedelta(hours=1)
    
    histories = DeviceHistory.objects.filter(
        device_id=device_id,
        timestamp__gte=start,
    ).order_by('timestamp')
    
    data = [
        {'timestamp': h.timestamp.isoformat(timespec='seconds'), 'value': h.value}
        for h in histories
    ]
    return JsonResponse({'data': data, 'device': DeviceSerializer(device).data})


@login_required
def alert_list(request):
    """获取告警列表"""
    device_type = request.GET.get('device_type')
    qs = AlertRecord.objects.all().order_by('-timestamp')[:50]
    
    if device_type:
        qs = qs.filter(device_type=device_type)
    
    data = AlertRecordSerializer(qs, many=True).data
    return JsonResponse({'data': data})


@login_required
@require_http_methods(['POST'])
def resolve_alert(request):
    """标记告警为已解决"""
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    alert_id = body.get('id')
    if not alert_id:
        return JsonResponse({'ok': False, 'msg': '参数错误'}, status=400)
    
    alert = AlertRecord.objects.filter(id=alert_id).first()
    if alert:
        alert.resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        return JsonResponse({'ok': True, 'msg': '已标记为已解决'})
    return JsonResponse({'ok': False, 'msg': '告警不存在'}, status=404)


class DeviceViewSet(viewsets.ModelViewSet):
    """设备 CRUD API"""
    queryset = Device.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return DeviceCreateSerializer
        return DeviceSerializer
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """设备统计"""
        stats = {
            'total': Device.objects.count(),
            'online': Device.objects.filter(status__in=[DeviceStatus.WORK, DeviceStatus.ON]).count(),
            'offline': Device.objects.filter(status=DeviceStatus.STOP).count(),
            'alerts': AlertRecord.objects.filter(resolved=False).count(),
        }
        return Response(DeviceStatsSerializer(stats).data)
    
    @action(detail=True, methods=['post'])
    def simulate(self, request, pk=None):
        """模拟单个设备"""
        device = self.get_object()
        _simulate_device(device)
        return Response(DeviceSerializer(device).data)


class DeviceHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    """设备历史 API"""
    queryset = DeviceHistory.objects.all()
    serializer_class = DeviceHistorySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        device_id = self.request.query_params.get('device')
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        return queryset


class AlertRuleViewSet(viewsets.ModelViewSet):
    """告警规则 CRUD API"""
    queryset = AlertRule.objects.all()
    serializer_class = AlertRuleSerializer
    permission_classes = [IsAuthenticated]


class AlertRecordViewSet(viewsets.ModelViewSet):
    """告警记录 API"""
    queryset = AlertRecord.objects.all()
    serializer_class = AlertRecordSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def resolve(self, request):
        """批量标记已解决"""
        alert_ids = request.data.get('ids', [])
        AlertRecord.objects.filter(id__in=alert_ids).update(
            resolved=True,
            resolved_at=timezone.now()
        )
        return Response({'status': 'success'})


class ImageRecognitionViewSet(viewsets.ModelViewSet):
    """图像识别 API"""
    queryset = ImageRecognition.objects.all()
    serializer_class = ImageRecognitionSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


def _call_ai_recognition(image_url, task_type):
    """调用AI识别服务"""
    import requests
    
    try:
        if task_type == 'ocr':
            api_url = 'https://api.juhe.cn/ocr/idcard'
            params = {'img': image_url, 'key': 'YOUR_API_KEY'}
        elif task_type == 'object':
            api_url = 'https://aip.baidubce.com/rest/2.0/image-classify/v1/object_detect'
            params = {'image': image_url, 'url': image_url}
        else:
            api_url = 'https://api.aliyun.com/visualization'
            params = {'imageUrl': image_url}
        
        response = requests.post(api_url, data=params, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        return {'error': str(e)}
    
    return {'error': '识别服务暂时不可用'}


def _simple_recognition(image_url, task_type):
    """简单模拟识别结果 - 实际项目中替换为真实AI API"""
    import random
    
    if task_type == 'object':
        objects = [
            {'name': 'person', 'confidence': 0.95, 'bbox': [100, 100, 300, 400]},
            {'name': 'chair', 'confidence': 0.82, 'bbox': [150, 300, 250, 380]},
            {'name': 'table', 'confidence': 0.78, 'bbox': [50, 350, 350, 450]},
            {'name': 'lamp', 'confidence': 0.91, 'bbox': [280, 50, 320, 150]},
            {'name': 'window', 'confidence': 0.88, 'bbox': [20, 20, 180, 200]},
        ]
        result = {'objects': random.sample(objects, random.randint(1, 3))}
        
    elif task_type == 'ocr':
        result = {
            'texts': [
                {'content': 'IoT Device Monitor', 'confidence': 0.98},
                {'content': 'Temperature: 25°C', 'confidence': 0.95},
                {'content': 'Humidity: 60%', 'confidence': 0.93},
            ]
        }
        
    elif task_type == 'classify':
        categories = ['indoor', 'outdoor', 'industrial', 'office', 'home']
        result = {
            'category': random.choice(categories),
            'confidence': random.uniform(0.75, 0.95),
            'tags': random.sample(['smart', 'connected', 'monitor', 'sensor'], 2)
        }
        
    elif task_type == 'face':
        result = {
            'faces': [
                {'age': 30, 'gender': 'male', 'emotion': 'neutral', 'confidence': 0.89}
            ]
        }
    else:
        result = {'message': '未知识别类型'}
    
    return result


@login_required
@require_http_methods(['POST'])
def recognize_image(request):
    """图像识别接口"""
    try:
        body = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
    
    image_url = body.get('image_url', '')
    task_type = body.get('task_type', 'object')
    
    if not image_url:
        return JsonResponse({'ok': False, 'msg': '请提供图片URL'}, status=400)
    
    result = _simple_recognition(image_url, task_type)
    
    confidence = 0
    if 'objects' in result:
        confidence = max([o.get('confidence', 0) for o in result['objects']], default=0)
    elif 'confidence' in result:
        confidence = result['confidence']
    
    record = ImageRecognition.objects.create(
        image_url=image_url,
        task_type=task_type,
        result=result,
        confidence=confidence,
        user=request.user
    )
    
    return JsonResponse({
        'ok': True,
        'data': ImageRecognitionSerializer(record).data
    })


@login_required
def recognition_history(request):
    """获取识别历史"""
    records = ImageRecognition.objects.filter(user=request.user)[:20]
    return JsonResponse({
        'data': ImageRecognitionSerializer(records, many=True).data
    })


@login_required
def recognition_page(request):
    """图像识别页面"""
    return render(request, 'recognition.html', {'active_nav': 'recognition'})


@login_required
@require_http_methods(['POST'])
def recognize_upload(request):
    """图片文件上传识别接口"""
    from .ai_service import AIService
    
    image_file = request.FILES.get('image')
    task_type = request.POST.get('task_type', 'object')
    
    if not image_file:
        return JsonResponse({'ok': False, 'msg': '请选择图片文件'}, status=400)
    
    import base64
    try:
        image_file.seek(0)
        image_data = base64.b64encode(image_file.read()).decode('utf-8')
        image_src = f'data:{image_file.content_type};base64,{image_data}'
    except Exception as e:
        return JsonResponse({'ok': False, 'msg': '图片读取失败'}, status=400)
    
    try:
        ai_result = AIService.recognize(image_src, task_type)
        
        if ai_result and isinstance(ai_result, dict) and 'error' not in str(ai_result):
            result = ai_result
        else:
            result = _simple_recognition(image_src, task_type)
    except Exception as e:
        result = _simple_recognition(image_src, task_type)
    
    confidence = 0
    if 'objects' in result:
        confidence = max([o.get('confidence', 0) for o in result['objects']], default=0)
    elif 'confidence' in result:
        confidence = result['confidence']
    
    record = ImageRecognition.objects.create(
        image_url=image_src[:500],
        task_type=task_type,
        result=result,
        confidence=confidence,
        user=request.user
    )
    
    return JsonResponse({
        'ok': True,
        'data': ImageRecognitionSerializer(record).data
    })


@login_required
@require_http_methods(['POST'])
def upload_avatar(request):
    """上传用户头像"""
    from .models import UserProfile
    avatar_file = request.FILES.get('avatar')
    
    if not avatar_file:
        return JsonResponse({'ok': False, 'msg': '请选择图片文件'}, status=400)
    
    if not avatar_file.content_type.startswith('image/'):
        return JsonResponse({'ok': False, 'msg': '请选择图片文件'}, status=400)
    
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    profile.avatar = avatar_file
    profile.save()
    
    avatar_url = None
    if profile.avatar:
        if request.is_secure():
            protocol = 'https'
        else:
            protocol = 'http'
        avatar_url = f'{protocol}://{request.get_host()}/media/{profile.avatar.name}'
    
    return JsonResponse({
        'ok': True,
        'avatar_url': avatar_url
    })


@login_required
def get_user_info(request):
    """获取用户信息"""
    from .models import UserProfile
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    avatar_url = None
    if profile.avatar:
        if request.is_secure():
            protocol = 'https'
        else:
            protocol = 'http'
        avatar_url = f'{protocol}://{request.get_host()}/media/{profile.avatar.name}'
    return JsonResponse({
        'username': request.user.username,
        'email': request.user.email or '',
        'first_name': request.user.first_name or '',
        'last_name': request.user.last_name or '',
        'phone': profile.phone or '',
        'bio': profile.bio or '',
        'avatar_url': avatar_url,
        'is_superuser': request.user.is_superuser,
        'last_login': request.user.last_login.isoformat() if request.user.last_login else None,
        'date_joined': request.user.date_joined.isoformat(),
    })


@login_required
def export_data(request):
    """数据导出接口"""
    from .export import export_devices_csv, export_history_csv, export_alerts_csv
    
    data_type = request.GET.get('type', 'devices')
    
    if data_type == 'devices':
        devices = Device.objects.all()
        return export_devices_csv(devices)
    elif data_type == 'history':
        device_id = request.GET.get('device_id')
        if device_id:
            history = DeviceHistory.objects.filter(device_id=device_id)
        else:
            history = DeviceHistory.objects.all()[:1000]
        return export_history_csv(history)
    elif data_type == 'alerts':
        alerts = AlertRecord.objects.all()
        return export_alerts_csv(alerts)
    
    return JsonResponse({'ok': False, 'msg': '无效的导出类型'})


@login_required
def mqtt_connect(request):
    """MQTT 连接"""
    if request.method == 'POST':
        import json
        try:
            body = json.loads(request.body)
        except:
            return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
        
        host = body.get('host', '')
        port = int(body.get('port', 1883))
        username = body.get('username', '')
        password = body.get('password', '')
        
        if not host:
            return JsonResponse({'ok': False, 'msg': '请输入主机地址'}, status=400)
        
        from .mqtt_service import get_mqtt_service
        mqtt = get_mqtt_service()
        mqtt.configure(host, port, username, password)
        
        if mqtt.connect():
            from .mqtt_service import handle_device_data
            mqtt.subscribe('iot/+/data', handle_device_data)
            return JsonResponse({'ok': True, 'msg': '连接成功'})
        else:
            return JsonResponse({'ok': False, 'msg': '连接失败'})
    
    return JsonResponse({'ok': False, 'msg': '不支持的方法'})


@login_required
def mqtt_status(request):
    """MQTT 状态"""
    from .mqtt_service import get_mqtt_service
    mqtt = get_mqtt_service()
    return JsonResponse({
        'connected': mqtt._running if hasattr(mqtt, '_running') else False,
        'config': mqtt._connect_config
    })


@login_required
def tcp_start(request):
    """启动 TCP 服务器"""
    if request.method == 'POST':
        import json
        try:
            body = json.loads(request.body)
        except:
            return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
        
        host = body.get('host', '0.0.0.0')
        port = int(body.get('port', 8888))
        
        from .tcp_service import get_tcp_server
        tcp = get_tcp_server()
        tcp.configure(host, port)
        tcp.start()
        
        from .tcp_service import handle_tcp_device_data
        tcp.on_data(handle_tcp_device_data)
        
        return JsonResponse({'ok': True, 'msg': f'TCP 服务器已启动 {host}:{port}'})
    
    return JsonResponse({'ok': False, 'msg': '不支持的方法'})


@login_required
def tcp_status(request):
    """TCP 服务器状态"""
    from .tcp_service import get_tcp_server
    tcp = get_tcp_server()
    return JsonResponse({
        'running': tcp._running if hasattr(tcp, '_running') else False,
        'host': getattr(tcp, '_host', ''),
        'port': getattr(tcp, '_port', '')
    })


@login_required
def tcp_connections(request):
    """TCP 连接列表"""
    from .tcp_service import get_tcp_server
    tcp = get_tcp_server()
    return JsonResponse({'connections': tcp.get_connections()})


@login_required
def plugin_list(request):
    """插件列表"""
    from .plugin_system import get_plugin_manager
    manager = get_plugin_manager()
    return JsonResponse({'plugins': manager.list_plugins()})


@login_required
def plugin_load(request):
    """加载插件"""
    if request.method == 'POST':
        import json
        try:
            body = json.loads(request.body)
        except:
            return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
        
        plugin_name = body.get('name', '')
        
        if not plugin_name:
            return JsonResponse({'ok': False, 'msg': '请输入插件名称'}, status=400)
        
        from .plugin_system import get_plugin_manager
        manager = get_plugin_manager()
        ok, msg = manager.load_plugin(plugin_name)
        
        return JsonResponse({'ok': ok, 'msg': msg})
    
    return JsonResponse({'ok': False, 'msg': '不支持的方法'})


@login_required
def plugin_unload(request):
    """卸载插件"""
    if request.method == 'POST':
        import json
        try:
            body = json.loads(request.body)
        except:
            return JsonResponse({'ok': False, 'msg': '请求格式错误'}, status=400)
        
        plugin_name = body.get('name', '')
        
        from .plugin_system import get_plugin_manager
        manager = get_plugin_manager()
        ok, msg = manager.unload_plugin(plugin_name)
        
        return JsonResponse({'ok': ok, 'msg': msg})
    
    return JsonResponse({'ok': False, 'msg': '不支持的方法'})


def gateway_page(request):
    """设备接入页面"""
    return render(request, 'gateway.html', {'active_nav': 'gateway'})
