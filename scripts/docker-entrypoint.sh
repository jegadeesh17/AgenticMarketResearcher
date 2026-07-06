#!/bin/sh
set -e

python /app/scripts/wait_for_db.py
python -c "from src.database import init_db; init_db(); print('Database tables initialized')"

exec "$@"
