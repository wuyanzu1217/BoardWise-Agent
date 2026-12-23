FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Container use: bind all interfaces inside the container, publish the port
# explicitly, and set BOARD_ACCESS_TOKEN + BOARD_ALLOWED_HOSTS (see README).
ENV BOARD_HOST=0.0.0.0 BOARD_APP_PORT=8765
EXPOSE 8765
CMD ["python", "app.py", "--no-browser"]
