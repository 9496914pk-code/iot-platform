"""
MQTT 设备接入服务
支持订阅主题接收设备数据，发布消息控制设备
"""
import json
import threading
import time
from django.conf import settings
from django.db import transaction
import paho.mqtt.client as mqtt


class MQTTService:
    """MQTT 客户端服务"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.client = None
        self._running = False
        self._callbacks = {}
        self._connect_config = {}
    
    def configure(self, host, port, username='', password='', client_id='iot_platform'):
        """配置 MQTT 连接"""
        self._connect_config = {
            'host': host,
            'port': port,
            'username': username,
            'password': password,
            'client_id': client_id
        }
    
    def connect(self):
        """连接 MQTT 服务器"""
        if not self._connect_config:
            return False
        
        self.client = mqtt.Client(client_id=self._connect_config.get('client_id', 'iot_platform'))
        
        username = self._connect_config.get('username')
        password = self._connect_config.get('password')
        if username and password:
            self.client.username_pw_set(username, password)
        
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        
        try:
            self.client.connect(
                self._connect_config['host'],
                self._connect_config['port'],
                keepalive=60
            )
            self._running = True
            self.client.loop_start()
            return True
        except Exception as e:
            print(f'MQTT 连接失败: {e}')
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.client:
            self._running = False
            self.client.loop_stop()
            self.client.disconnect()
    
    def _on_connect(self, client, userdata, flags, rc):
        """连接回调"""
        if rc == 0:
            print(f'MQTT 连接成功')
            for topic in self._callbacks.keys():
                client.subscribe(topic)
        else:
            print(f'MQTT 连接失败, 返回码: {rc}')
    
    def _on_message(self, client, userdata, msg):
        """消息回调"""
        topic = msg.topic
        try:
            payload = json.loads(msg.payload.decode('utf-8'))
        except:
            payload = msg.payload.decode('utf-8')
        
        if topic in self._callbacks:
            self._callbacks[topic](topic, payload)
    
    def _on_disconnect(self, client, userdata, rc):
        """断开连接回调"""
        print(f'MQTT 已断开, 返回码: {rc}')
        if rc != 0 and self._running:
            time.sleep(5)
            self.connect()
    
    def subscribe(self, topic, callback):
        """订阅主题"""
        self._callbacks[topic] = callback
        if self.client and self._running:
            self.client.subscribe(topic)
    
    def publish(self, topic, payload, qos=0):
        """发布消息"""
        if self.client and self._running:
            if isinstance(payload, (dict, list)):
                payload = json.dumps(payload)
            self.client.publish(topic, payload, qos)


_mqtt_service = MQTTService()


def get_mqtt_service():
    """获取 MQTT 服务实例"""
    return _mqtt_service


def handle_device_data(topic, payload):
    """处理设备数据"""
    from iotapp.models import Device, DeviceHistory
    
    try:
        device_id = payload.get('device_id', '')
        device_name = payload.get('device_name', device_id)
        status = payload.get('status', 'online')
        
        # 提取数据
        data = payload.get('data', {})
        if isinstance(data, dict):
            value = data.get('value') or data.get('temperature') or data.get('humidity') or 0
        else:
            value = data
        
        # 根据设备ID判断类型
        device_type = 'sensor'
        if 'Temp' in device_id or 'temperature' in device_name:
            device_type = 'temperature'
        elif 'Humid' in device_id or 'humidity' in device_name:
            device_type = 'humidity'
        elif 'Light' in device_id:
            device_type = 'light'
        elif 'Light' in device_id or 'Smart' in device_id:
            device_type = 'switch'
        
        # 查找或创建设备
        device = Device.objects.filter(name=device_name).first()
        if not device:
            device = Device.objects.filter(device_id=device_id).first()
        
        if not device:
            device = Device.objects.create(
                name=device_name,
                device_id=device_id,
                device_type=device_type,
                status=status,
                location='MQTT自动接入',
                value=float(value)
            )
            print(f'[MQTT] 新建设备: {device_name} ({device_type})')
        else:
            device.value = float(value)
            device.status = status
            device.save()
        
        # 记录历史数据
        DeviceHistory.objects.create(
            device=device,
            value=float(value),
            device_type=device_type
        )
        
        # 检查告警规则
        try:
            from iotapp.alert_service import AlertService
            AlertService.check_device(device)
        except Exception as e:
            print(f'告警检查失败: {e}')
        
        print(f'[MQTT] 设备 {device_name} 数据: {value}')
        
    except Exception as e:
        print(f'处理设备数据失败: {e}')


def mqtt_control_device(device_name, command):
    """通过 MQTT 控制设备"""
    service = get_mqtt_service()
    topic = f'iot/device/{device_name}/control'
    service.publish(topic, command)
