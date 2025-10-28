# Dockerfile for Finnhub Proxy
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py ./

# Env expected at runtime: FINNHUB_TOKEN, optional PROXY_API_KEY, CORS_ALLOW_ORIGINS
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
