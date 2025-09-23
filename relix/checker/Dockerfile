FROM python:3.11-slim
WORKDIR /app
COPY ../../requirements.txt /app/requirements.txt
RUN pip install -r requirements.txt
COPY ../.. /app
EXPOSE 9002
CMD ["uvicorn","relix.checker.health_checker:app","--host","0.0.0.0","--port","9002"]
