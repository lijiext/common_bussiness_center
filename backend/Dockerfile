FROM python:3.12-slim

WORKDIR /app

# 先装依赖再拷代码，充分利用构建缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt psycopg2-binary pymysql

COPY . .

EXPOSE 8000

# 生产建议：多 worker + 反向代理（Nginx）终结 TLS
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
