from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Device, DeviceHistory, AlertRule, AlertRecord, ImageRecognition


class DeviceSerializer(serializers.ModelSerializer):
    """设备序列化器"""
    device_type_text = serializers.CharField(source='get_device_type_display', read_only=True)
    status_text = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Device
        fields = ['id', 'name', 'device_type', 'device_type_text', 'status', 'status_text', 
                  'value', 'location', 'description', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class DeviceCreateSerializer(serializers.ModelSerializer):
    """设备创建序列化器"""
    class Meta:
        model = Device
        fields = ['name', 'device_type', 'status', 'value', 'location', 'description']


class DeviceHistorySerializer(serializers.ModelSerializer):
    """设备历史记录序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = DeviceHistory
        fields = ['id', 'device', 'device_name', 'timestamp', 'value', 'device_type']


class AlertRuleSerializer(serializers.ModelSerializer):
    """告警规则序列化器"""
    device_type_text = serializers.CharField(source='get_device_type_display', read_only=True)
    direction_text = serializers.CharField(source='get_direction_display', read_only=True)
    
    class Meta:
        model = AlertRule
        fields = ['id', 'name', 'device_type', 'device_type_text', 'device_name', 
                  'threshold', 'direction', 'direction_text', 'enabled', 'email',
                  'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class AlertRecordSerializer(serializers.ModelSerializer):
    """告警记录序列化器"""
    device_type_text = serializers.CharField(source='get_device_type_display', read_only=True)
    
    class Meta:
        model = AlertRecord
        fields = ['id', 'device_name', 'device_type', 'device_type_text', 
                  'timestamp', 'value', 'message', 'is_read', 'resolved', 'resolved_at']


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['date_joined']


class DeviceStatsSerializer(serializers.Serializer):
    """设备统计序列化器"""
    total = serializers.IntegerField()
    online = serializers.IntegerField()
    offline = serializers.IntegerField()
    alerts = serializers.IntegerField()


class ImageRecognitionSerializer(serializers.ModelSerializer):
    """图像识别序列化器"""
    task_type_text = serializers.CharField(source='get_task_type_display', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ImageRecognition
        fields = ['id', 'image_url', 'task_type', 'task_type_text', 
                  'result', 'description', 'confidence', 'timestamp', 'username']
