# 测试文档

## 测试概览

- **总测试数**：33 个
- **测试框架**：Django TestCase + pytest
- **覆盖率**：核心功能全覆盖

## 运行测试

### 本地运行

```bash
# 激活虚拟环境
source .venv/Scripts\activate

# 运行所有测试
python manage.py test

# 运行特定测试类
python manage.py test iotapp.tests.DeviceModelTest
python manage.py test iotapp.tests.DeviceAPITest
python manage.py test iotapp.tests.AlertRuleTest

# 运行特定测试用例
python manage.py test iotapp.tests.DeviceControlTest.test_device_control_on

# 显示详细输出
python manage.py test -v 2
```

## 测试用例列表

### 1. DeviceModelTest (设备模型测试)

| 测试用例 | 说明 |
|---------|------|
| `test_create_temperature_device` | 创建温度传感器 |
| `test_create_light_device` | 创建照明灯 |
| `test_device_history` | 设备历史记录 |

### 2. DeviceAPITest (设备API测试)

| 测试用例 | 说明 |
|---------|------|
| `test_device_list` | 获取设备列表 |
| `test_device_create` | 创建设备 |
| `test_device_delete` | 删除设备 |

### 3. DeviceViewTest (设备视图测试)

| 测试用例 | 说明 |
|---------|------|
| `test_add_device_api` | 添加设备API |
| `test_delete_device_api` | 删除设备API |

### 4. DeviceStatsTest (设备统计测试)

| 测试用例 | 说明 |
|---------|------|
| `test_device_stats` | 设备统计接口 |

### 5. AlertRuleTest (告警规则测试)

| 测试用例 | 说明 |
|---------|------|
| `test_create_alert_rule` | 创建告警规则 |
| `test_alert_rule_trigger_gt` | 告警规则-大于阈值 |
| `test_alert_rule_trigger_lt` | 告警规则-小于阈值 |

### 6. AlertRecordTest (告警记录测试)

| 测试用例 | 说明 |
|---------|------|
| `test_alert_record_create` | 创建告警记录 |
| `test_alert_record_resolve` | 解决告警 |

### 7. ImageRecognitionTest (图像识别测试)

| 测试用例 | 说明 |
|---------|------|
| `test_recognition_history` | 识别历史记录 |

### 8. MQTTServiceTest (MQTT服务测试)

| 测试用例 | 说明 |
|---------|------|
| `test_mqtt_service_singleton` | MQTT服务单例 |
| `test_mqtt_configure` | MQTT配置 |

### 9. PluginSystemTest (插件系统测试)

| 测试用例 | 说明 |
|---------|------|
| `test_plugin_manager_singleton` | 插件管理器单例 |
| `test_plugin_list` | 插件列表 |

### 10. TCPServerTest (TCP服务器测试)

| 测试用例 | 说明 |
|---------|------|
| `test_tcp_server_singleton` | TCP服务器单例 |
| `test_tcp_configure` | TCP配置 |

### 11. DeviceControlTest (设备控制测试)

| 测试用例 | 说明 |
|---------|------|
| `test_device_control_on` | 开启设备 |
| `test_device_control_off` | 关闭设备 |

### 12. AlertServiceTest (告警服务测试)

| 测试用例 | 说明 |
|---------|------|
| `test_alert_rule_condition_gt` | 告警-大于条件 |
| `test_alert_rule_condition_lt` | 告警-小于条件 |
| `test_alert_rule_disabled` | 禁用告警规则 |

## 测试输出示例

```
Creating test database for alias 'default'...
...........................................................
----------------------------------------------------------------------
Ran 33 tests in 7.818s

OK
Destroying test database for alias 'default'...
```

## 持续集成

可在 GitHub Actions 中配置：

```yaml
name: Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: |
          python manage.py test
```

## 注意事项

1. 测试使用内存数据库，无需担心数据污染
2. 测试自动创建/销毁数据库
3. 部分测试需要 Redis 连接（会自动降级到内存缓存）
