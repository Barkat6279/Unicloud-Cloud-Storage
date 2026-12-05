FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UNICLOUD_DATA=/var/lib/unicloud BIND_HOST=0.0.0.0 PORT=8000
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY backend backend
COPY frontend frontend
COPY serve.py manage.py manage_backend.py setup_accounts.py ./
RUN useradd --uid 10001 --create-home unicloud && mkdir -p /var/lib/unicloud /backups && chown unicloud:unicloud /var/lib/unicloud /backups
USER 10001
EXPOSE 8000
CMD ["python","serve.py"]
