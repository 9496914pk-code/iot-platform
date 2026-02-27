from django.db import models
from django.utils import timezone


class DeviceType(models.TextChoices):
    TEMPERATURE = 'temp', '温度传感器'
    HUMIDITY = 'humi', '湿度传感器'
    LIGHT = 'light', '照明灯'


class DeviceStatus(models.TextChoices):
    WORK = 'work', '工作中'
    STOP = 'stop', '已停止'
    ON = 'on', '开启'
    OFF = 'off', '关闭'


class Device(models.Model):
    """通用设备模型 - 支持多种设备类型"""
    name = models.CharField(max_length=50, unique=True, verbose_name='设备名称')
    device_type = models.CharField(max_length=10, choices=DeviceType.choices, verbose_name='设备类型')
    status = models.CharField(max_length=10, choices=DeviceStatus.choices, default=DeviceStatus.WORK, verbose_name='状态')
    value = models.FloatField(default=0, verbose_name='当前值')
    location = models.CharField(max_length=100, blank=True, verbose_name='位置')
    description = models.CharField(max_length=200, blank=True, verbose_name='描述')
    threshold_max = models.FloatField(null=True, blank=True, verbose_name='最大值阈值')
    threshold_min = models.FloatField(null=True, blank=True, verbose_name='最小值阈值')
    alert_enabled = models.BooleanField(default=True, verbose_name='启用告警')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'device'
        ordering = ['-created_at']
        verbose_name = '设备'
        verbose_name_plural = '设备'

    def __str__(self):
        return f'{self.get_device_type_display()}({self.name})'

    @property
    def status_text(self):
        return self.get_status_display()


class DeviceHistory(models.Model):
    """统一历史记录模型"""
    DEVICE_TYPE_CHOICES = DeviceType.choices
    
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='histories')
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    value = models.FloatField()
    device_type = models.CharField(max_length=10, choices=DEVICE_TYPE_CHOICES)

    class Meta:
        db_table = 'device_history'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', '-timestamp']),
            models.Index(fields=['device_type', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.device.name}: {self.value} @ {self.timestamp}'


class AlertRule(models.Model):
    """告警规则"""
    DEVICE_TYPE_CHOICES = DeviceType.choices
    DIRECTION_CHOICES = (
        ('gt', '大于'),
        ('lt', '小于'),
        ('eq', '等于'),
        ('gte', '大于等于'),
        ('lte', '小于等于'),
    )
    NOTIFY_CHOICES = (
        ('email', '邮件'),
        ('sms', '短信'),
        ('web', '网页'),
        ('all', '全部'),
    )
    
    name = models.CharField(max_length=50, unique=True, verbose_name='规则名称')
    device = models.ForeignKey('Device', on_delete=models.CASCADE, null=True, blank=True, related_name='alert_rules', verbose_name='关联设备')
    device_type = models.CharField(max_length=10, choices=DEVICE_TYPE_CHOICES, verbose_name='设备类型')
    threshold = models.FloatField(verbose_name='阈值')
    direction = models.CharField(max_length=5, choices=DIRECTION_CHOICES, verbose_name='比较方式')
    notify_method = models.CharField(max_length=10, choices=NOTIFY_CHOICES, default='web', verbose_name='通知方式')
    enabled = models.BooleanField(default=True, verbose_name='启用')
    email = models.EmailField(blank=True, verbose_name='告警邮箱')
    phone = models.CharField(max_length=20, blank=True, verbose_name='手机号')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'alert_rule'
        verbose_name = '告警规则'
        verbose_name_plural = '告警规则'

    def __str__(self):
        return f'{self.name}: {self.device_type} {self.direction} {self.threshold}'
    
    def check_condition(self, value):
        """检查值是否触发告警"""
        if not self.enabled:
            return False
        
        if self.direction == 'gt':
            return value > self.threshold
        elif self.direction == 'lt':
            return value < self.threshold
        elif self.direction == 'eq':
            return value == self.threshold
        elif self.direction == 'gte':
            return value >= self.threshold
        elif self.direction == 'lte':
            return value <= self.threshold
        return False


class AlertRecord(models.Model):
    """告警记录"""
    DEVICE_TYPE_CHOICES = DeviceType.choices
    
    device_name = models.CharField(max_length=50, verbose_name='设备名称')
    device_type = models.CharField(max_length=10, choices=DEVICE_TYPE_CHOICES, verbose_name='设备类型')
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    value = models.FloatField(verbose_name='告警值')
    message = models.CharField(max_length=200, verbose_name='告警信息')
    is_read = models.BooleanField(default=False, verbose_name='已读')
    resolved = models.BooleanField(default=False, verbose_name='已解决')
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'alert_record'
        ordering = ['-timestamp']
        verbose_name = '告警记录'
        verbose_name_plural = '告警记录'

    def __str__(self):
        return f'{self.device_name}: {self.message}'


class UserProfile(models.Model):
    """用户扩展信息"""
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True, verbose_name='手机号')
    bio = models.TextField(blank=True, verbose_name='个人简介')
    avatar = models.ImageField(upload_to='avatars/', blank=True, verbose_name='头像')

    class Meta:
        db_table = 'user_profile'
        verbose_name = '用户资料'
        verbose_name_plural = '用户资料'


class ImageRecognition(models.Model):
    """图像识别记录"""
    TASK_TYPE_CHOICES = (
        ('object', '目标检测'),
        ('ocr', '文字识别'),
        ('classify', '图像分类'),
        ('face', '人脸识别'),
    )
    
    image_url = models.URLField(blank=True, verbose_name='图片URL')
    task_type = models.CharField(max_length=20, choices=TASK_TYPE_CHOICES, default='object', verbose_name='识别类型')
    result = models.JSONField(default=dict, verbose_name='识别结果')
    description = models.TextField(blank=True, verbose_name='描述')
    confidence = models.FloatField(default=0, verbose_name='置信度')
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, related_name='recognitions')

    class Meta:
        db_table = 'image_recognition'
        ordering = ['-timestamp']
        verbose_name = '图像识别'
        verbose_name_plural = '图像识别'

    def __str__(self):
        return f'{self.get_task_type_display()} - {self.timestamp}'
