"""
TCP 设备接入服务
支持 TCP 长连接，接收设备数据
"""
import socket
import threading
import json
import selectors
from django.conf import settings


class TCPConnection:
    """TCP 连接对象"""
    
    def __init__(self, conn_id, socket, address):
        self.conn_id = conn_id
        self.socket = socket
        self.address = address
        self.device_name = None
        self.last_heartbeat = None
    
    def send(self, data):
        """发送数据"""
        try:
            if isinstance(data, (dict, list)):
                data = json.dumps(data)
            self.socket.sendall(data.encode('utf-8'))
            return True
        except Exception as e:
            print(f'发送数据失败: {e}')
            return False
    
    def close(self):
        """关闭连接"""
        try:
            self.socket.close()
        except:
            pass


class TCPServer:
    """TCP 服务器"""
    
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
        self.server_socket = None
        self._running = False
        self._connections = {}
        self._conn_counter = 0
        self._lock = threading.Lock()
        self._callbacks = {}
    
    def configure(self, host='0.0.0.0', port=8888):
        """配置服务器"""
        self._host = host
        self._port = port
    
    def start(self):
        """启动服务器"""
        if self._running:
            return
        
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self._host, self._port))
        self.server_socket.listen(50)
        self.server_socket.setblocking(False)
        
        self._running = True
        self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._accept_thread.start()
        print(f'TCP 服务器已启动: {self._host}:{self._port}')
    
    def stop(self):
        """停止服务器"""
        self._running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
    
    def _accept_loop(self):
        """接受连接循环"""
        while self._running:
            try:
                conn, addr = self.server_socket.accept()
                conn.setblocking(False)
                
                with self._lock:
                    self._conn_counter += 1
                    conn_id = self._conn_counter
                    connection = TCPConnection(conn_id, conn, addr)
                    self._connections[conn_id] = connection
                
                thread = threading.Thread(target=self._handle_connection, args=(conn_id,), daemon=True)
                thread.start()
                
            except Exception as e:
                if self._running:
                    print(f'接受连接失败: {e}')
    
    def _handle_connection(self, conn_id):
        """处理连接"""
        connection = None
        buffer = b''
        
        with self._lock:
            connection = self._connections.get(conn_id)
        
        if not connection:
            return
        
        while self._running:
            try:
                data = connection.socket.recv(4096)
                if not data:
                    break
                
                buffer += data
                
                while b'\n' in buffer:
                    line, buffer = buffer.split(b'\n', 1)
                    try:
                        message = json.loads(line.decode('utf-8'))
                        self._process_message(connection, message)
                    except json.JSONDecodeError:
                        pass
                
                connection.last_heartbeat = threading.current_thread().name
                
            except BlockingIOError:
                continue
            except Exception as e:
                break
        
        with self._lock:
            if conn_id in self._connections:
                del self._connections[conn_id]
        
        try:
            connection.socket.close()
        except:
            pass
    
    def _process_message(self, connection, message):
        """处理消息"""
        msg_type = message.get('type')
        
        if msg_type == 'register':
            connection.device_name = message.get('device_name')
            connection.send({'type': 'register', 'status': 'ok'})
        
        elif msg_type == 'data':
            if connection.device_name:
                if 'data_callback' in self._callbacks:
                    self._callbacks['data_callback'](connection.device_name, message.get('data'))
        
        elif msg_type == 'heartbeat':
            connection.send({'type': 'heartbeat', 'status': 'ok'})
    
    def on_data(self, callback):
        """注册数据回调"""
        self._callbacks['data_callback'] = callback
    
    def send_to_device(self, device_name, data):
        """发送数据到设备"""
        with self._lock:
            for conn in self._connections.values():
                if conn.device_name == device_name:
                    return conn.send(data)
        return False
    
    def get_connections(self):
        """获取所有连接"""
        with self._lock:
            return [
                {
                    'id': c.conn_id,
                    'device_name': c.device_name,
                    'address': c.address
                }
                for c in self._connections.values()
            ]


_tcp_server = TCPServer()


def get_tcp_server():
    """获取 TCP 服务器实例"""
    return _tcp_server


def handle_tcp_device_data(device_name, data):
    """处理 TCP 设备数据"""
    from iotapp.models import Device
    
    try:
        value = float(data) if isinstance(data, (int, float)) else float(data.get('value', 0))
        
        device = Device.objects.filter(name=device_name).first()
        if device:
            device.value = value
            device.save()
            
            from iotapp.models import DeviceHistory
            DeviceHistory.objects.create(
                device=device,
                value=value,
                device_type=device.device_type
            )
    except Exception as e:
        print(f'处理设备数据失败: {e}')
