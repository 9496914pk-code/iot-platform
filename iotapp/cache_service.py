"""
缓存服务
"""
from django.core.cache import cache


class CacheService:
    """缓存服务"""
    
    @staticmethod
    def get(key, default=None):
        """获取缓存"""
        return cache.get(key, default)
    
    @staticmethod
    def set(key, value, timeout=300):
        """设置缓存"""
        cache.set(key, value, timeout)
    
    @staticmethod
    def delete(key):
        """删除缓存"""
        cache.delete(key)
    
    @staticmethod
    def get_or_set(key, callable_func, timeout=300):
        """获取或设置缓存"""
        return cache.get_or_set(key, callable_func, timeout)
    
    @staticmethod
    def device_stats():
        """缓存设备统计"""
        return CacheService.get_or_set('device_stats', lambda: None, 60)
    
    @staticmethod
    def invalidate_device_stats():
        """清除设备统计缓存"""
        CacheService.delete('device_stats')
    
    @staticmethod
    def device_list():
        """缓存设备列表"""
        return CacheService.get_or_set('device_list', lambda: None, 30)
    
    @staticmethod
    def invalidate_device_list():
        """清除设备列表缓存"""
        CacheService.delete('device_list')
