"""
告警通知服务 - 邮件发送
"""
import threading
from django.conf import settings
from django.core.mail import send_mail


def send_alert_email(subject, message, recipient_list):
    """异步发送告警邮件"""
    def _send():
        try:
            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@localhost')
            send_mail(
                subject=subject,
                message=message,
                from_email=from_email,
                recipient_list=recipient_list if isinstance(recipient_list, list) else [recipient_list],
                fail_silently=False,
            )
            print(f'[邮件通知] 已发送告警邮件到 {recipient_list}')
        except Exception as e:
            print(f'[邮件通知] 发送失败: {e}')
    
    thread = threading.Thread(target=_send)
    thread.daemon = True
    thread.start()
