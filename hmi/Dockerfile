FROM python:3.12-slim

RUN useradd --create-home --uid 10002 app
WORKDIR /app

COPY common/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY hmi/hmi.py ./
USER app

EXPOSE 9100
CMD ["python", "hmi.py"]
