#!/bin/sh
set -e

echo "Initializing database..."
python -m db.init_db

echo "Starting Uvicorn server..."
exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log
