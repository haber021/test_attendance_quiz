#!/usr/bin/env bash
# Run Gunicorn with sensible defaults for multi-worker production
# Enhanced with connection error handling and robustness features
# Usage: WORKERS=4 THREADS=4 PORT=8000 ./run_gunicorn.sh

set -euo pipefail

# Configuration with intelligent defaults
: ${WORKERS:=$(($(nproc --ignore=1) * 2 + 1 2>/dev/null || echo 3))}
: ${THREADS:=4}
: ${PORT:=8000}
: ${TIMEOUT:=90}  # Timeout for requests (90 seconds)
: ${KEEPALIVE:=5}  # Keep-alive connections (5 seconds)
: ${MAX_REQUESTS:=1000}  # Restart workers after this many requests (prevents memory leaks)
: ${MAX_REQUESTS_JITTER:=100}  # Random jitter to prevent all workers restarting at once

echo "========================================================="
echo "Starting Gunicorn with Enhanced Connection Handling"
echo "========================================================="
echo "Configuration:"
echo "  Workers: ${WORKERS}"
echo "  Threads per worker: ${THREADS}"
echo "  Port: ${PORT}"
echo "  Request timeout: ${TIMEOUT}s"
echo "  Keep-alive: ${KEEPALIVE}s"
echo "  Max requests per worker: ${MAX_REQUESTS}"
echo "========================================================="
echo ""

# Create logs directory if it doesn't exist
mkdir -p logs

exec gunicorn core.wsgi:application \
  --bind 0.0.0.0:${PORT} \
  --workers ${WORKERS} \
  --worker-class gthread \
  --threads ${THREADS} \
  --timeout ${TIMEOUT} \
  --keep-alive ${KEEPALIVE} \
  --max-requests ${MAX_REQUESTS} \
  --max-requests-jitter ${MAX_REQUESTS_JITTER} \
  --worker-tmp-dir /dev/shm \
  --access-logfile logs/gunicorn-access.log \
  --error-logfile logs/gunicorn-error.log \
  --log-level info \
  --capture-output \
  --enable-stdio-inheritance

