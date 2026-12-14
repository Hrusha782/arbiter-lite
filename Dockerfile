FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --uid 10001 --create-home appuser && install -d -o appuser /data
ENV DATABASE_URL=sqlite:////data/arbiter-lite.db
COPY app/ ./app/

ARG APP_VERSION=0.1.0
ARG IMAGE_SOURCE=https://github.com/Hrusha782/arbiter-lite
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.source=${IMAGE_SOURCE}
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
