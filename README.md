# 物联网设备管理平台

**技术栈**：Django 5.x + DRF + Channels + MQTT + WebSocket

一个功能完整的物联网平台，适合作为简历项目展示。

## 功能特性

### 核心功能
- 设备管理（温度/湿度/光照/智能设备）
- 实时数据可视化（ECharts 曲线图）
- AI 图像识别（百度 AI API 集成）
- 告警系统（动态规则配置、邮件通知）

### 通信协议
- **MQTT**：设备数据上报、远程控制
- **TCP**：支持 TCP 协议设备接入
- **WebSocket**：实时状态推送（替代轮询）

### 工程化
- 33 个测试用例（pytest）
- Redis 缓存（带降级）
- API 限流、安全防护
- Docker 一键部署

## 快速开始

### 本地开发

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/Scripts/activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 迁移数据库
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 运行服务器
python manage.py runserver
```

### Docker 部署

```bash
# 生产环境启动
docker-compose up -d

# 访问
# Web: http://localhost
# WebSocket: ws://localhost:8001
```

### MQTT 设备模拟

```bash
# 启动模拟设备
python iotapp/device_simulator.py --count 5 --interval 5

# 启动 MQTT 订阅服务
python manage.py start_mqtt --host broker.emqx.io
```

## 项目结构

```
iot_platform/
├── iotapp/
│   ├── models.py          # 数据模型
│   ├── views.py          # 视图接口
│   ├── serializers.py    # DRF 序列化
│   ├── urls.py           # 路由配置
│   ├── consumers.py      # WebSocket 消费者
│   ├── mqtt_service.py   # MQTT 服务
│   ├── tcp_service.py    # TCP 服务
│   ├── plugin_system.py  # 插件系统
│   ├── ai_service.py     # AI 识别服务
│   ├── alert_service.py  # 告警服务
│   └── tests.py          # 测试用例
├── templates/            # 前端模板
├── deploy/               # 部署配置
└── docker-compose.yml    # Docker 配置
```

## API 文档

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/devices/` | GET/POST | 设备列表/创建 |
| `/api/status/` | GET | 更新设备状态 |
| `/api/device/control/` | POST | 控制设备开关 |
| `/api/alerts/` | GET | 告警记录 |
| `/api/recognize/upload/` | POST | 图像识别 |

## 测试

```bash
# 运行所有测试
python manage.py test

# 运行特定测试
python manage.py test iotapp.tests.DeviceControlTest
```

## 扩展方向

- 接入真实硬件（ESP8266/树莓派）
- 使用 Vue/React 重构前端
- 添加 Celery 异步任务
- 集成 Prometheus 监控
