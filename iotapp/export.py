"""
数据导出服务 - CSV/Excel
"""
import csv
import io
from datetime import datetime
from django.http import HttpResponse


def export_devices_csv(devices):
    """导出设备数据为CSV"""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', '名称', '类型', '状态', '当前值', '位置', '描述', '创建时间'])
    
    for d in devices:
        writer.writerow([
            d.id,
            d.name,
            d.get_device_type_display(),
            d.get_status_display(),
            d.value,
            d.location or '',
            d.description or '',
            d.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    response = HttpResponse(output.getvalue(), content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="devices_{datetime.now().strftime("%Y%m%d")}.csv"'
    return response


def export_history_csv(history):
    """导出历史数据为CSV"""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['设备名称', '设备类型', '数值', '时间'])
    
    for h in history:
        writer.writerow([
            h.device.name,
            h.get_device_type_display(),
            h.value,
            h.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    response = HttpResponse(output.getvalue(), content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="history_{datetime.now().strftime("%Y%m%d")}.csv"'
    return response


def export_alerts_csv(alerts):
    """导出告警数据为CSV"""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['设备名称', '设备类型', '数值', '消息', '时间', '是否已解决'])
    
    for a in alerts:
        writer.writerow([
            a.device_name,
            a.get_device_type_display(),
            a.value,
            a.message,
            a.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            '是' if a.resolved else '否'
        ])
    
    response = HttpResponse(output.getvalue(), content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="alerts_{datetime.now().strftime("%Y%m%d")}.csv"'
    return response
