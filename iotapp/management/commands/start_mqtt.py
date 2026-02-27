from django.core.management.base import BaseCommand
from iotapp.mqtt_service import get_mqtt_service, handle_device_data


class Command(BaseCommand):
    help = '启动 MQTT 订阅服务'

    def add_arguments(self, parser):
        parser.add_argument('--host', default='broker.emqx.io', help='MQTT Broker 地址')
        parser.add_argument('--port', type=int, default=1883, help='MQTT Broker 端口')
        parser.add_argument('--username', default='', help='MQTT 用户名')
        parser.add_argument('--password', default='', help='MQTT 密码')

    def handle(self, *args, **options):
        host = options['host']
        port = options['port']
        username = options['username']
        password = options['password']

        self.stdout.write(self.style.SUCCESS('=== 启动 MQTT 订阅服务 ==='))
        self.stdout.write(f'Broker: {host}:{port}')

        service = get_mqtt_service()
        service.configure(host, port, username, password, client_id='iot_platform_subscriber')

        if service.connect():
            service.subscribe('iot/+/data', handle_device_data)
            self.stdout.write(self.style.SUCCESS('已订阅主题: iot/+/data'))
            self.stdout.write(self.style.SUCCESS('按 Ctrl+C 停止'))
            
            try:
                import time
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING('\n停止 MQTT 服务'))
                service.disconnect()
        else:
            self.stdout.write(self.style.ERROR('连接 MQTT Broker 失败'))
