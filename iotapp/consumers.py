import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from datetime import timedelta


class DeviceStatusConsumer(AsyncWebsocketConsumer):
    """设备状态实时推送 WebSocket 消费者"""
    
    async def connect(self):
        self.room_group_name = 'device_status'
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
        self.is_running = True
        asyncio.create_task(self.send_periodic_updates())
    
    async def disconnect(self, close_code):
        self.is_running = False
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
    
    async def receive(self, text_data):
        """接收前端消息"""
        try:
            data = json.loads(text_data)
            if data.get('type') == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong', 'timestamp': str(timezone.now())}))
        except json.JSONDecodeError:
            pass
    
    async def send_periodic_updates(self):
        """定时推送设备状态"""
        from iotapp.models import Device
        
        while self.is_running:
            try:
                devices = await self.get_all_devices()
                await self.send(text_data=json.dumps({
                    'type': 'device_update',
                    'devices': devices,
                    'timestamp': str(timezone.now())
                }))
            except Exception:
                pass
            await asyncio.sleep(5)
    
    @database_sync_to_async
    def get_all_devices(self):
        from iotapp.serializers import DeviceSerializer
        from iotapp.models import Device
        devices = Device.objects.all()
        return DeviceSerializer(devices, many=True).data
    
    async def device_update(self, event):
        """处理设备更新消息"""
        await self.send(text_data=json.dumps(event['data']))
    
    async def alert_notification(self, event):
        """处理告警通知"""
        await self.send(text_data=json.dumps({
            'type': 'alert',
            'data': event['data']
        }))


class AlertConsumer(AsyncWebsocketConsumer):
    """告警实时推送"""
    
    async def connect(self):
        self.room_group_name = 'alerts'
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
    
    async def alert_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'alert_update',
            'data': event['data']
        }))
