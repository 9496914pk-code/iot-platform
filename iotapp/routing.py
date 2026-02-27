from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/devices/$', consumers.DeviceStatusConsumer.as_asgi()),
    re_path(r'ws/alerts/$', consumers.AlertConsumer.as_asgi()),
]
