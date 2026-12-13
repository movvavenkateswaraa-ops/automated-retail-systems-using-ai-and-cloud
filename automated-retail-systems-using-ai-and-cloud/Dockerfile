FROM python:3.12-slim
WORKDIR /app
COPY *.py ./
ENV PORT=8080 DB_PATH=/tmp/retail.db
EXPOSE 8080
CMD ["python", "app.py"]
