.PHONY: help install dev run test deploy clean docker-build docker-up docker-down

help:
	@echo "IoT Platform - Makefile"
	@echo ""
	@echo "可用命令:"
	@echo "  make install      - 安装依赖"
	@echo "  make dev          - 开发模式运行"
	@echo "  make run          - 生产模式运行 (Gunicorn)"
	@echo "  make test         - 运行测试"
	@echo "  make clean        - 清理缓存"
	@echo "  make docker-build - 构建 Docker 镜像"
	@echo "  make docker-up    - 启动 Docker 容器"
	@echo "  make docker-down  - 停止 Docker 容器"

install:
	pip install -r requirements.txt

dev:
	python manage.py runserver

run:
	gunicorn -c deploy/gunicorn.conf.py iot_platform.wsgi:application

test:
	python manage.py test iotapp

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down
