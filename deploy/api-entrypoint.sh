#!/bin/sh
set -eu

# 启动 API / Worker 前先应用数据库迁移（幂等）
cd /app/backend
python -m alembic upgrade head

cd /app
exec "$@"
