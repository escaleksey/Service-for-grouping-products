FROM python:3.12-slim

WORKDIR /app

COPY web_service/backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app

EXPOSE 8000

CMD ["python", "-m", "web_service.backend.main"]
