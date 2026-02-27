import multiprocessing

bind = "127.0.0.1:8000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
timeout = 120
keepalive = 5

max_requests = 1000
max_requests_jitter = 50

accesslog = "-"
errorlog = "-"
loglevel = "info"

preload_app = True

def on_starting(server):
    print("Gunicorn 启动中...")

def on_reload(server):
    print("Gunicorn 重新加载...")

def when_ready(server):
    print(f"Gunicorn 已就绪，监听 {bind}")

def on_exit(server):
    print("Gunicorn 关闭...")
