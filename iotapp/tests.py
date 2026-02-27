from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from iotapp.models import Device, DeviceHistory, AlertRule, AlertRecord, DeviceType, DeviceStatus, ImageRecognition


class DeviceModelTest(TestCase):
    """设备模型测试"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
    
    def test_create_temperature_device(self):
        """创建温度传感器"""
        device = Device.objects.create(
            name='温度传感器1',
            device_type=DeviceType.TEMPERATURE,
            status=DeviceStatus.WORK,
            value=25.5
        )
        self.assertEqual(device.device_type, DeviceType.TEMPERATURE)
        self.assertEqual(device.status, DeviceStatus.WORK)
        self.assertEqual(device.value, 25.5)
    
    def test_create_light_device(self):
        """创建照明灯"""
        device = Device.objects.create(
            name='客厅灯',
            device_type=DeviceType.LIGHT,
            status=DeviceStatus.ON,
            value=1
        )
        self.assertEqual(device.device_type, DeviceType.LIGHT)
        self.assertEqual(device.status, DeviceStatus.ON)
    
    def test_device_unique_name(self):
        """设备名称唯一性"""
        Device.objects.create(
            name='test_device',
            device_type=DeviceType.TEMPERATURE
        )
        with self.assertRaises(Exception):
            Device.objects.create(
                name='test_device',
                device_type=DeviceType.HUMIDITY
            )


class DeviceHistoryTest(TestCase):
    """设备历史记录测试"""
    
    def setUp(self):
        self.device = Device.objects.create(
            name='测试设备',
            device_type=DeviceType.TEMPERATURE,
            value=25.0
        )
    
    def test_create_history(self):
        """创建历史记录"""
        history = DeviceHistory.objects.create(
            device=self.device,
            value=25.5,
            device_type=DeviceType.TEMPERATURE
        )
        self.assertEqual(history.device, self.device)
        self.assertEqual(history.value, 25.5)
    
    def test_history_ordering(self):
        """历史记录按时间倒序"""
        import time
        DeviceHistory.objects.create(device=self.device, value=20.0, device_type=DeviceType.TEMPERATURE)
        time.sleep(0.01)
        DeviceHistory.objects.create(device=self.device, value=25.0, device_type=DeviceType.TEMPERATURE)
        
        histories = list(DeviceHistory.objects.all()[:2])
        self.assertGreater(histories[0].timestamp, histories[1].timestamp)


class AlertRuleTest(TestCase):
    """告警规则测试"""
    
    def setUp(self):
        self.rule = AlertRule.objects.create(
            name='高温告警',
            device_type=DeviceType.TEMPERATURE,
            threshold=30.0,
            direction='gt',
            enabled=True
        )
    
    def test_create_alert_rule(self):
        """创建告警规则"""
        self.assertEqual(self.rule.name, '高温告警')
        self.assertEqual(self.rule.threshold, 30.0)
        self.assertTrue(self.rule.enabled)
    
    def test_alert_rule_trigger_gt(self):
        """测试大于阈值触发告警"""
        value = 35.0
        triggered = (self.rule.direction == 'gt' and value > self.rule.threshold)
        self.assertTrue(triggered)
    
    def test_alert_rule_trigger_lt(self):
        """测试小于阈值触发告警"""
        self.rule.direction = 'lt'
        value = 20.0
        triggered = (self.rule.direction == 'lt' and value < self.rule.threshold)
        self.assertTrue(triggered)


class AlertRecordTest(TestCase):
    """告警记录测试"""
    
    def setUp(self):
        self.device = Device.objects.create(
            name='测试设备',
            device_type=DeviceType.TEMPERATURE
        )
    
    def test_create_alert_record(self):
        """创建告警记录"""
        alert = AlertRecord.objects.create(
            device_name='测试设备',
            device_type=DeviceType.TEMPERATURE,
            value=35.0,
            message='温度超过阈值'
        )
        self.assertFalse(alert.is_read)
        self.assertFalse(alert.resolved)
    
    def test_resolve_alert(self):
        """标记告警为已解决"""
        from django.utils import timezone
        alert = AlertRecord.objects.create(
            device_name='测试设备',
            device_type=DeviceType.TEMPERATURE,
            value=35.0,
            message='温度超过阈值'
        )
        alert.resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        
        updated = AlertRecord.objects.get(id=alert.id)
        self.assertTrue(updated.resolved)
        self.assertIsNotNone(updated.resolved_at)


class DeviceAPITest(TestCase):
    """设备 API 测试"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client.force_authenticate(user=self.user)
        
        self.device = Device.objects.create(
            name='API测试设备',
            device_type=DeviceType.TEMPERATURE,
            status=DeviceStatus.WORK,
            value=25.0
        )
    
    def test_device_list(self):
        """测试设备列表 API"""
        response = self.client.get('/api/devices/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_device_create(self):
        """测试创建设备"""
        response = self.client.post('/api/devices/', {
            'name': '新建设备',
            'device_type': 'temp',
            'status': 'work',
            'value': 20.0
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
    def test_device_update(self):
        """测试更新设备"""
        response = self.client.patch(f'/api/devices/{self.device.id}/', {
            'value': 30.0
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_device_delete(self):
        """测试删除设备"""
        response = self.client.delete(f'/api/devices/{self.device.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
    
    def test_device_stats(self):
        """测试设备统计"""
        response = self.client.get('/api/devices/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class AlertAPITest(TestCase):
    """告警 API 测试"""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client.force_authenticate(user=self.user)
        
        self.alert = AlertRecord.objects.create(
            device_name='测试设备',
            device_type=DeviceType.TEMPERATURE,
            value=35.0,
            message='温度告警'
        )
    
    def test_alert_list(self):
        """测试告警列表"""
        response = self.client.get('/api/alerts/')
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_302_FOUND])
    
    def test_resolve_alert(self):
        """测试标记告警已解决"""
        response = self.client.post('/api/alerts/resolve/', {'ids': [self.alert.id]})
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_302_FOUND])


class DeviceViewTest(TestCase):
    """设备视图测试"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client.force_login(self.user)
        
        self.device = Device.objects.create(
            name='测试设备',
            device_type=DeviceType.TEMPERATURE,
            status=DeviceStatus.WORK,
            value=25.0
        )
    
    def test_device_list_view(self):
        """测试设备列表页面"""
        response = self.client.get('/devices/')
        self.assertEqual(response.status_code, 200)
    
    def test_add_device_api(self):
        """测试添加设备 API"""
        response = self.client.post('/api/add/', {
            'device_type': 'temp',
            'name': '新设备'
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Device.objects.filter(name='新设备').exists())
    
    def test_delete_device_api(self):
        """测试删除设备 API"""
        response = self.client.post('/api/delete/', {
            'id': self.device.id
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Device.objects.filter(id=self.device.id).exists())


class DeviceStatsTest(TestCase):
    """设备统计测试"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client.force_login(self.user)
    
    def test_device_stats(self):
        """测试设备统计"""
        Device.objects.create(name='设备1', device_type=DeviceType.TEMPERATURE, status=DeviceStatus.WORK)
        Device.objects.create(name='设备2', device_type=DeviceType.LIGHT, status=DeviceStatus.ON)
        Device.objects.create(name='设备3', device_type=DeviceType.HUMIDITY, status=DeviceStatus.STOP)
        
        response = self.client.get('/api/status/')
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn('devices', data)


class ImageRecognitionTest(TestCase):
    """图像识别测试"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client.force_login(self.user)
    
    def test_recognition_history(self):
        """测试识别历史"""
        ImageRecognition.objects.create(
            image_url='http://example.com/test.jpg',
            task_type='object',
            result={'objects': [{'name': 'test', 'confidence': 0.9}]},
            confidence=0.9,
            user=self.user
        )
        
        response = self.client.get('/api/recognition/history/')
        self.assertEqual(response.status_code, 200)


class MQTTServiceTest(TestCase):
    """MQTT 服务测试"""
    
    def test_mqtt_service_singleton(self):
        """测试 MQTT 服务单例"""
        from iotapp.mqtt_service import MQTTService
        s1 = MQTTService()
        s2 = MQTTService()
        self.assertIs(s1, s2)
    
    def test_mqtt_configure(self):
        """测试 MQTT 配置"""
        from iotapp.mqtt_service import MQTTService
        mqtt = MQTTService()
        mqtt.configure('localhost', 1883, 'user', 'pass')
        self.assertEqual(mqtt._connect_config['host'], 'localhost')


class PluginSystemTest(TestCase):
    """插件系统测试"""
    
    def test_plugin_manager_singleton(self):
        """测试插件管理器单例"""
        from iotapp.plugin_system import PluginManager
        m1 = PluginManager()
        m2 = PluginManager()
        self.assertIs(m1, m2)
    
    def test_plugin_list(self):
        """测试插件列表"""
        from iotapp.plugin_system import get_plugin_manager
        manager = get_plugin_manager()
        plugins = manager.list_plugins()
        self.assertIsInstance(plugins, list)


class TCPServerTest(TestCase):
    """TCP 服务器测试"""
    
    def test_tcp_server_singleton(self):
        """测试 TCP 服务器单例"""
        from iotapp.tcp_service import TCPServer
        s1 = TCPServer()
        s2 = TCPServer()
        self.assertIs(s1, s2)
    
    def test_tcp_configure(self):
        """测试 TCP 配置"""
        from iotapp.tcp_service import TCPServer
        tcp = TCPServer()
        tcp.configure('0.0.0.0', 8888)
        self.assertEqual(tcp._host, '0.0.0.0')
        self.assertEqual(tcp._port, 8888)


class DeviceControlTest(TestCase):
    """设备控制测试"""
    
    def setUp(self):
        from django.test import Client
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client = Client()
        self.client.login(username='testuser', password='testpass')
        self.device = Device.objects.create(
            name='智能灯',
            device_type=DeviceType.LIGHT,
            status=DeviceStatus.OFF,
            value=0
        )
    
    def test_device_control_on(self):
        """测试开启设备"""
        response = self.client.post('/api/device/control/', {
            'device_id': self.device.id,
            'command': 'on'
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 'on')
        self.assertEqual(self.device.value, 1)
    
    def test_device_control_off(self):
        """测试关闭设备"""
        self.device.status = 'on'
        self.device.value = 1
        self.device.save()
        
        response = self.client.post('/api/device/control/', {
            'device_id': self.device.id,
            'command': 'off'
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 'off')
        self.assertEqual(self.device.value, 0)


class AlertServiceTest(TestCase):
    """告警服务测试"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.device = Device.objects.create(
            name='温度传感器1',
            device_type=DeviceType.TEMPERATURE,
            status=DeviceStatus.WORK,
            value=25.0
        )
    
    def test_alert_rule_condition_gt(self):
        """测试告警规则大于条件"""
        rule = AlertRule.objects.create(
            name='高温告警',
            device_type=DeviceType.TEMPERATURE,
            threshold=30.0,
            direction='gt',
            enabled=True
        )
        self.assertTrue(rule.check_condition(35.0))
        self.assertFalse(rule.check_condition(25.0))
    
    def test_alert_rule_condition_lt(self):
        """测试告警规则小于条件"""
        rule = AlertRule.objects.create(
            name='低温告警',
            device_type=DeviceType.TEMPERATURE,
            threshold=20.0,
            direction='lt',
            enabled=True
        )
        self.assertTrue(rule.check_condition(15.0))
        self.assertFalse(rule.check_condition(25.0))
    
    def test_alert_rule_disabled(self):
        """测试禁用告警规则"""
        rule = AlertRule.objects.create(
            name='禁用告警',
            device_type=DeviceType.TEMPERATURE,
            threshold=30.0,
            direction='gt',
            enabled=False
        )
        self.assertFalse(rule.check_condition(35.0))
