"""
监控服务 - 日志收集和运行指标
"""
import time
import psutil
import logging
from django.core.cache import cache
from datetime import datetime


logger = logging.getLogger(__name__)


class MonitoringService:
    """监控服务"""
    
    @staticmethod
    def log_request(request, response, duration):
        """记录请求日志"""
        logger.info(
            f"请求: {request.method} {request.path} "
            f"状态: {response.status_code} 耗时: {duration:.3f}s"
        )
    
    @staticmethod
    def log_error(request, exception):
        """记录错误日志"""
        logger.error(
            f"错误: {request.method} {request.path} "
            f"异常: {str(exception)}"
        )
    
    @staticmethod
    def get_system_metrics():
        """获取系统指标"""
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'cpu_percent': cpu,
                'memory_percent': memory.percent,
                'memory_used': memory.used // (1024 * 1024),
                'memory_total': memory.total // (1024 * 1024),
                'disk_percent': disk.percent,
                'disk_used': disk.used // (1024 * 1024 * 1024),
                'disk_total': disk.total // (1024 * 1024 * 1024),
            }
        except Exception as e:
            logger.error(f"获取系统指标失败: {e}")
            return {}
    
    @staticmethod
    def get_app_metrics():
        """获取应用指标"""
        from iotapp.models import Device, DeviceHistory, AlertRecord
        
        try:
            return {
                'total_devices': Device.objects.count(),
                'total_history': DeviceHistory.objects.count(),
                'total_alerts': AlertRecord.objects.count(),
                'unresolved_alerts': AlertRecord.objects.filter(resolved=False).count(),
            }
        except Exception as e:
            logger.error(f"获取应用指标失败: {e}")
            return {}
    
    @staticmethod
    def get_metrics():
        """获取所有指标"""
        cache_key = 'system_metrics'
        metrics = cache.get(cache_key)
        
        if metrics is None:
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'system': MonitoringService.get_system_metrics(),
                'app': MonitoringService.get_app_metrics(),
            }
            cache.set(cache_key, metrics, 60)
        
        return metrics


class RequestTimingMiddleware:
    """请求耗时中间件"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        start_time = time.time()
        
        response = self.get_response(request)
        
        duration = time.time() - start_time
        
        if duration > 1:
            MonitoringService.log_request(request, response, duration)
        
        return response


class ErrorLoggingMiddleware:
    """错误日志中间件"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        return self.get_response(request)
    
    def process_exception(self, request, exception):
        MonitoringService.log_error(request, exception)
        return None
