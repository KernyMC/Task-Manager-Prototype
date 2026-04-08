FROM python:3.11-slim

# Install wget for Auth Proxy
RUN apt-get update && apt-get install -y curl wget \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Install AlloyDB Auth Proxy
RUN wget -O /usr/local/bin/alloydb-auth-proxy \
      https://storage.googleapis.com/alloydb-auth-proxy/v1.13.1/alloydb-auth-proxy.linux.amd64 \
    && chmod +x /usr/local/bin/alloydb-auth-proxy

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY task_manager/ ./task_manager/
COPY frontend.py   ./frontend.py
COPY start.sh      ./start.sh
RUN chmod +x start.sh

EXPOSE 8080

ENV GOOGLE_GENAI_USE_VERTEXAI=TRUE

CMD ["/bin/bash", "start.sh"]
