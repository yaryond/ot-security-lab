FROM python:3.12-slim

# Run as a non-root user; the PLC never needs privileges.
RUN useradd --create-home --uid 10001 app
WORKDIR /app

COPY common/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY plc/tunnel.py plc/plc.py ./
USER app

EXPOSE 502
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
    CMD python -c "import socket; socket.create_connection(('127.0.0.1',502),2).close()"

CMD ["python", "plc.py"]
