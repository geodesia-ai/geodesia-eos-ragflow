FROM python:3.12-slim
RUN pip install --no-cache-dir httpx==0.28.1 && mkdir /data && chown nobody /data
WORKDIR /plugin
COPY app app
COPY eos_core eos_core
COPY web web
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER nobody
EXPOSE 8780
HEALTHCHECK --interval=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8780/health', timeout=5)"
CMD ["python", "-m", "app.server"]
