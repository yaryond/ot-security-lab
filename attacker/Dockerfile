FROM python:3.12-slim

RUN useradd --create-home --uid 10003 app
WORKDIR /app

COPY common/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY attacker/probe.py ./
USER app

# Idle by default; run the probe on demand with `make probe`.
CMD ["sleep", "infinity"]
