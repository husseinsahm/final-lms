#!/usr/bin/env bash
set -e

echo ">>> Starting PostgreSQL with auto-initialization..."

# Initialize the database directory if it’s empty
if [ -z "$(ls -A /var/lib/postgresql/data 2>/dev/null)" ]; then
  echo ">>> Detected empty data directory, running initdb..."
  gosu postgres initdb
fi

# Start PostgreSQL in the background using gosu (to run as postgres user)
echo ">>> Launching postgres in background..."
gosu postgres postgres -D /var/lib/postgresql/data &

# Wait until PostgreSQL is ready to accept connections
until pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" -h "127.0.0.1" > /dev/null 2>&1; do
  echo ">>> Waiting for PostgreSQL to be ready..."
  sleep 2
done

echo ">>> PostgreSQL is ready. Running Python DB initializer..."
python3 /docker-entrypoint-initdb.d/init_db.py || echo ">>> [Warning] Python init failed or already applied."

echo ">>> Initialization complete. Keeping PostgreSQL running..."
wait -n
