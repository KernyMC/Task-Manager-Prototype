#!/bin/bash
set -e

echo "▶ Starting AlloyDB Auth Proxy..."
alloydb-auth-proxy \
    "projects/${PROJECT_ID}/locations/${REGION}/clusters/task-manager-cluster/instances/task-manager-primary" \
    --port=5432 &

echo "⏳ Waiting for Auth Proxy to be ready..."
sleep 4

echo "🗄️  Initializing database..."
python task_manager/init_db.py

echo "⚙️  Starting ADK api_server on 127.0.0.1:8000..."
adk api_server --host 127.0.0.1 --port 8000 &

echo "⏳ Waiting for ADK server to be ready..."
sleep 4

echo "🌐 Starting frontend on 0.0.0.0:8080..."
exec python frontend.py
