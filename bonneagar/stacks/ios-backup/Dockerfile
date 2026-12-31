FROM python:3.13.3-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libimobiledevice-utils \
    libplist-utils \
    libusb-1.0-0 \
    rclone \
    socat \
    sqlite3 \
    usbmuxd \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    "cryptography>=49.0.0" \
    "fastapi>=0.115.0,<0.140" \
    "iphone-backup-decrypt>=0.8.0" \
    "pymobiledevice3>=4.23.0" \
    "uvicorn>=0.32.0"

RUN groupadd -g 65532 nonroot && useradd -u 65532 -g 65532 -m -s /bin/sh nonroot

WORKDIR /app
COPY inspector_app.py /app/inspector_app.py
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh

USER 65532:65532
EXPOSE 8096

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["uvicorn", "inspector_app:app", "--host", "0.0.0.0", "--port", "8096"]
