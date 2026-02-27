"""
插件系统
支持动态加载 Python 插件，实现功能扩展
"""
import os
import sys
import importlib
import threading
from pathlib import Path
from django.conf import settings


class Plugin:
    """插件基类"""
    
    name = 'base_plugin'
    version = '1.0.0'
    description = ''
    
    def on_load(self):
        """加载时回调"""
        pass
    
    def on_unload(self):
        """卸载时回调"""
        pass
    
    def on_device_data(self, device_name, data):
        """设备数据回调"""
        pass
    
    def on_alert(self, alert):
        """告警回调"""
        pass


class PluginManager:
    """插件管理器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._plugins = {}
        self._plugin_paths = []
    
    def add_plugin_path(self, path):
        """添加插件目录"""
        if os.path.isdir(path):
            self._plugin_paths.append(path)
            if path not in sys.path:
                sys.path.insert(0, path)
    
    def load_plugin(self, plugin_name):
        """加载插件"""
        try:
            module = importlib.import_module(plugin_name)
            
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, Plugin) and attr != Plugin:
                    plugin = attr()
                    self._plugins[plugin.name] = plugin
                    plugin.on_load()
                    return True, f'插件 {plugin.name} 加载成功'
            
            return False, '未找到插件类'
        
        except Exception as e:
            return False, f'加载失败: {e}'
    
    def unload_plugin(self, plugin_name):
        """卸载插件"""
        if plugin_name in self._plugins:
            plugin = self._plugins[plugin_name]
            plugin.on_unload()
            del self._plugins[plugin_name]
            return True, f'插件 {plugin_name} 已卸载'
        return False, '插件不存在'
    
    def get_plugin(self, plugin_name):
        """获取插件"""
        return self._plugins.get(plugin_name)
    
    def list_plugins(self):
        """列出所有插件"""
        return [
            {
                'name': p.name,
                'version': p.version,
                'description': p.description
            }
            for p in self._plugins.values()
        ]
    
    def on_device_data(self, device_name, data):
        """设备数据事件"""
        for plugin in self._plugins.values():
            try:
                plugin.on_device_data(device_name, data)
            except Exception as e:
                print(f'插件 {plugin.name} 处理设备数据失败: {e}')
    
    def on_alert(self, alert):
        """告警事件"""
        for plugin in self._plugins.values():
            try:
                plugin.on_alert(alert)
            except Exception as e:
                print(f'插件 {plugin.name} 处理告警失败: {e}')


class ExamplePlugin(Plugin):
    """示例插件 - 温度告警"""
    
    name = 'temp_alert'
    version = '1.0.0'
    description = '温度超过阈值自动告警'
    
    def on_device_data(self, device_name, data):
        """处理设备数据"""
        from iotapp.models import Device
        
        try:
            device = Device.objects.filter(name=device_name).first()
            if device and device.device_type == 'temp':
                if device.value > 35:
                    from iotapp.models import AlertRecord
                    AlertRecord.objects.create(
                        device_name=device_name,
                        device_type='temp',
                        value=device.value,
                        message=f'温度告警: {device.value}°C'
                    )
        except Exception as e:
            print(f'温度告警插件错误: {e}')


_plugin_manager = PluginManager()


def get_plugin_manager():
    """获取插件管理器"""
    return _plugin_manager
