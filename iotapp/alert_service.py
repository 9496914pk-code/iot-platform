"""
告警服务 - 检查告警规则并发送通知
"""
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from .models import AlertRule, AlertRecord, Device


class AlertService:
    """告警服务"""
    
    @staticmethod
    def check_device(device):
        """检查设备是否触发告警规则"""
        if device.status in ('offline', 'stop'):
            return
        
        value = device.value
        rules = AlertRule.objects.filter(
            device_type=device.device_type,
            enabled=True
        )
        
        if device.name:
            rules = rules.filter(device__name=device.name) | rules.filter(device__isnull=True)
        
        for rule in rules:
            if rule.check_condition(value):
                AlertService.create_alert(device, rule, value)
                AlertService.send_notification(rule, device, value)
    
    @staticmethod
    @transaction.atomic
    def create_alert(device, rule, value):
        """创建告警记录"""
        if not AlertRecord.objects.filter(
            device_name=device.name,
            rule=rule,
            resolved=False
        ).exists():
            AlertRecord.objects.create(
                device_name=device.name,
                device_type=device.device_type,
                rule=rule,
                value=value,
                threshold=rule.threshold,
                message=f'{device.name} 触发告警: {value} {rule.get_direction_display()} {rule.threshold}'
            )
    
    @staticmethod
    def send_notification(rule, device, value):
        """发送告警通知"""
        if rule.notify_method in ('email', 'all') and rule.email:
            try:
                send_mail(
                    subject=f'IoT告警: {device.name}',
                    message=f'设备 {device.name} 当前值: {value}\n告警规则: {rule.name}\n阈值: {rule.threshold}',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[rule.email],
                    fail_silently=False,
                )
            except Exception as e:
                print(f'发送邮件失败: {e}')
        
        if rule.notify_method in ('sms', 'all') and rule.phone:
            print(f'[SMS] 发送告警到 {rule.phone}: {device.name} = {value}')


def check_all_devices():
    """检查所有设备的告警规则"""
    devices = Device.objects.all()
    for device in devices:
        AlertService.check_device(device)
