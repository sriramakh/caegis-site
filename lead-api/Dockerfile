FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data GEO_DB=/app/geo/dbip-country-lite.mmdb
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && useradd --system --uid 10001 --home /app app \
 && mkdir -p /data /app/geo && chown app:app /data
# Offline DB-IP Lite country database (CC BY 4.0, https://db-ip.com/). Attribution is on the site footer and privacy page.
COPY geo/dbip-country-lite.mmdb.gz /tmp/dbip-country-lite.mmdb.gz
RUN gunzip -c /tmp/dbip-country-lite.mmdb.gz > /app/geo/dbip-country-lite.mmdb \
 && rm /tmp/dbip-country-lite.mmdb.gz \
 && python -c "from pathlib import Path; p=Path('/app/geo/dbip-country-lite.mmdb'); assert p.stat().st_size>10000, p.stat().st_size"
COPY app.py .
USER app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/health', timeout=2)"
# X-Forwarded-For is handled in app.py (TRUSTED_PROXIES), so uvicorn must not rewrite the client address itself.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--no-proxy-headers", "--no-access-log"]
