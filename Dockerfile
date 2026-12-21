FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY app ./app
COPY migrations ./migrations
COPY run.py .
RUN mkdir -p /app/instance
ENV FLASK_ENV=production
EXPOSE 5020
CMD ["sh","-c","flask --app run db upgrade && gunicorn -b 0.0.0.0:${PORT:-5020} run:app"]
