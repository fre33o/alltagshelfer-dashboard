# Radicale CalDAV server, fixed version (built once, no download on every start)
FROM python:3.12-slim
RUN pip install --no-cache-dir "radicale==3.5.*"
CMD ["python", "-m", "radicale", "--config", "/etc/radicale/config"]
