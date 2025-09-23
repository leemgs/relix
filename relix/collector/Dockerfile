FROM python:3.11-slim
WORKDIR /app
COPY ../../requirements.txt /app/requirements.txt
RUN pip install -r requirements.txt
COPY ../.. /app
EXPOSE 9001
CMD ["uvicorn","relix.collector.receiver_api:app","--host","0.0.0.0","--port","9001"]
