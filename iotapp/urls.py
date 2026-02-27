from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'devices', views.DeviceViewSet, basename='device')
router.register(r'histories', views.DeviceHistoryViewSet, basename='history')
router.register(r'alert-rules', views.AlertRuleViewSet, basename='alertrule')
router.register(r'alerts', views.AlertRecordViewSet, basename='alert')
router.register(r'recognitions', views.ImageRecognitionViewSet, basename='recognition')

urlpatterns = [
    path('', views.home, name='home'),
    path('devices/', views.devices, name='devices'),
    path('alerts-page/', views.alerts_page, name='alerts_page'),
    path('device-types/', views.device_types_page, name='device_types'),
    path('user/', views.user_page, name='user_page'),
    path('recognition/', views.recognition_page, name='recognition_page'),
    path('gateway/', views.gateway_page, name='gateway_page'),
    path('api/status/', views.update_and_get_status, name='update_status'),
    path('api/add/', views.add_device, name='add_device'),
    path('api/delete/', views.delete_device, name='delete_device'),
    path('api/device/control/', views.device_control, name='device_control'),
    path('api/device/update/', views.update_device, name='update_device'),
    path('api/device/<int:device_id>/history/', views.device_history, name='device_history'),
    path('api/alerts/', views.alert_list, name='alerts'),
    path('api/alerts/resolve/', views.resolve_alert, name='resolve_alert'),
    path('api/recognize/', views.recognize_image, name='recognize_image'),
    path('api/recognize/upload/', views.recognize_upload, name='recognize_upload'),
    path('api/recognition/history/', views.recognition_history, name='recognition_history'),
    path('api/user/avatar/', views.upload_avatar, name='upload_avatar'),
    path('api/user/info/', views.get_user_info, name='get_user_info'),
    path('api/export/', views.export_data, name='export_data'),
    path('api/mqtt/connect/', views.mqtt_connect, name='mqtt_connect'),
    path('api/mqtt/status/', views.mqtt_status, name='mqtt_status'),
    path('api/tcp/start/', views.tcp_start, name='tcp_start'),
    path('api/tcp/status/', views.tcp_status, name='tcp_status'),
    path('api/tcp/connections/', views.tcp_connections, name='tcp_connections'),
    path('api/plugins/', views.plugin_list, name='plugin_list'),
    path('api/plugins/load/', views.plugin_load, name='plugin_load'),
    path('api/plugins/unload/', views.plugin_unload, name='plugin_unload'),
    path('api/', include(router.urls)),
]
