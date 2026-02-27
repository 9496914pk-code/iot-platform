#!/usr/bin/env python3
"""
物联网设备模拟器
模拟ESP8266/树莓派通过MQTT协议上报数据
"""
import json
import random
import time
import threading
from datetime import datetime

try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("请安装 paho-mqtt: pip install paho-mqtt")
    exit(1)


class IoTDeviceSimulator:
    """物联网设备模拟器"""
    
    def __init__(self, device_id, device_name, broker_host='localhost', broker_port=1883):
        self.device_id = device_id
        self.device_name = device_name
        self.broker_host = broker_host
        self.broker_port = broker_port
        
        self.client = mqtt.Client(client_id=f"simulator_{device_id}")
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        
        self.running = False
        self.interval = 5  # 上报间隔（秒）
        
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print(f"[{self.device_name}] 连接MQTT成功")
        else:
            print(f"[{self.device_name}] 连接MQTT失败, 返回码: {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        print(f"[{self.device_name}] 断开连接")
    
    def connect(self):
        """连接MQTT Broker"""
        try:
            self.client.connect(self.broker_host, self.broker_port, keepalive=60)
            self.client.loop_start()
            return True
        except Exception as e:
            print(f"[{self.device_name}] 连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        self.running = False
        self.client.loop_stop()
        self.client.disconnect()
    
    def generate_data(self):
        """生成模拟数据"""
        # 模拟温度传感器 (范围: 15-35°C)
        temperature = round(random.uniform(15, 35), 1)
        
        # 模拟湿度传感器 (范围: 30-80%)
        humidity = round(random.uniform(30, 80), 1)
        
        # 模拟光照传感器 (范围: 0-1000 lux)
        light = random.randint(0, 1000)
        
        # 模拟设备状态
        status = random.choice(['online', 'online', 'online', 'offline'])
        
        # 模拟设备值（根据设备类型）
        value = random.uniform(0, 100)
        
        return {
            'device_id': self.device_id,
            'device_name': self.device_name,
            'timestamp': datetime.now().isoformat(),
            'status': status,
            'data': {
                'temperature': temperature,
                'humidity': humidity,
                'light': light,
                'value': round(value, 2)
            }
        }
    
    def publish_data(self):
        """发布数据到MQTT主题"""
        topic = f'iot/{self.device_id}/data'
        payload = json.dumps(self.generate_data())
        
        result = self.client.publish(topic, payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"[{self.device_name}] 上报数据: {payload[:100]}...")
        else:
            print(f"[{self.device_name}] 发布失败")
    
    def start_reporting(self, interval=5):
        """开始定时上报"""
        self.interval = interval
        self.running = True
        
        def report_loop():
            while self.running:
                self.publish_data()
                time.sleep(self.interval)
        
        thread = threading.Thread(target=report_loop, daemon=True)
        thread.start()
        return thread


def main():
    """主函数 - 模拟多个设备"""
    import argparse
    
    parser = argparse.ArgumentParser(description='IoT设备模拟器')
    parser.add_argument('--broker', default='broker.emqx.io', help='MQTT Broker地址')
    parser.add_argument('--port', type=int, default=1883, help='MQTT Broker端口（默认1883）')
    parser.add_argument('--count', type=int, default=3, help='模拟设备数量')
    parser.add_argument('--interval', type=int, default=5, help='上报间隔(秒)')
    args = parser.parse_args()
    
    devices = []
    
    # 创建多个模拟设备
    device_types = [
        ('TempSensor', '温度传感器'),
        ('HumiditySensor', '湿度传感器'),
        ('LightSensor', '光照传感器'),
        ('SmartLight', '智能灯'),
        ('SmartPlug', '智能插座'),
    ]
    
    print(f"=== IoT设备模拟器 ===")
    print(f"Broker: {args.broker}:{args.port}")
    print(f"设备数量: {args.count}")
    print(f"上报间隔: {args.interval}秒")
    print("=" * 30)
    
    for i in range(args.count):
        device_type, device_name = device_types[i % len(device_types)]
        device_id = f"{device_type}_{i+1:03d}"
        
        device = IoTDeviceSimulator(
            device_id=device_id,
            device_name=f"{device_name}-{i+1}",
            broker_host=args.broker,
            broker_port=args.port
        )
        
        if device.connect():
            device.start_reporting(args.interval)
            devices.append(device)
        
        time.sleep(0.5)  # 避免同时连接
    
    print(f"\n已启动 {len(devices)} 个设备")
    print("按 Ctrl+C 停止\n")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在停止设备...")
        for device in devices:
            device.disconnect()
        print("所有设备已停止")


if __name__ == '__main__':
    main()
