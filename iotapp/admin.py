from django.contrib import admin
from .models import Device, DeviceHistory, AlertRule, AlertRecord, UserProfile


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'device_type', 'status', 'value', 'location', 'created_at')
    list_filter = ('device_type', 'status')
    search_fields = ('name', 'location')
    ordering = ('-created_at',)


@admin.register(DeviceHistory)
class DeviceHistoryAdmin(admin.ModelAdmin):
    list_display = ('device', 'device_type', 'value', 'timestamp')
    list_filter = ('device_type', 'timestamp')
    ordering = ('-timestamp',)


@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'device', 'device_type', 'threshold', 'direction', 'enabled', 'email')
    list_filter = ('device_type', 'enabled')
    search_fields = ('name', 'device__name')


@admin.register(AlertRecord)
class AlertRecordAdmin(admin.ModelAdmin):
    list_display = ('device_name', 'device_type', 'value', 'message', 'is_read', 'resolved', 'timestamp')
    list_filter = ('device_type', 'is_read', 'resolved')
    search_fields = ('device_name', 'message')
    ordering = ('-timestamp',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'bio')
    search_fields = ('user__username', 'phone')
