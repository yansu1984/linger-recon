#!/bin/bash
# Clean restart with privileged postgres
set -uo pipefail
cd "$(dirname "$0")"

echo "=== 1. Stopping all services ==="
docker compose down 2>&1

echo "=== 2. Removing postgres data volume ==="
docker volume rm linger_simplexai-postgres-data 2>/dev/null && echo "  volume removed" || echo "  no volume"

echo "=== 3. Starting services ==="
docker compose up --detach --wait 2>&1

echo "=== 4. Status ==="
docker ps -a --format '{{.Names}}\t{{.Status}}' | grep linger

echo "=== 5. Postgres log ==="
sleep 3
docker logs --tail 20 linger-postgres-1 2>&1

echo "=== 6. Health check ==="
docker exec linger-postgres-1 pg_isready 2>&1


