# API 与 Worker 共用的后端镜像；构建上下文为仓库根目录
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# RapidOCR 依赖的 OpenCV 运行时需要 libGL 与 glib
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY app/backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY app/ /app/
COPY deploy/api-entrypoint.sh /usr/local/bin/leaseguard-entrypoint.sh
RUN chmod 0755 /usr/local/bin/leaseguard-entrypoint.sh \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin leaseguard \
    && mkdir -p /data \
    && chown -R leaseguard:leaseguard /data

USER leaseguard

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/leaseguard-entrypoint.sh"]
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
