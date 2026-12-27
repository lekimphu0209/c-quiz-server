#!/bin/bash
set -e

mkdir -p /data
mkdir -p /app/logs

if [ -f ./server ]; then
    # production image ships a prebuilt release binary — skip compiling
    echo "[Server] Using prebuilt binary './server'."
elif [ -f Makefile ]; then
    # dev mode: source tree is bind-mounted, rebuild inside the container
    echo "[Server] Building project with make..."
    make clean 2>/dev/null || true
    make
    if [ ! -f ./server ]; then
        echo "[Server] Binary './server' not found after make."
        exec tail -f /dev/null
    fi
else
    echo "[Server] No binary and no Makefile. Container waiting for source code..."
    exec tail -f /dev/null
fi

echo "[Server] Starting C Quiz Server on port ${PORT:-5000}..."
./server &
SERVER_PID=$!

# forward stop signals so docker stop still shuts the server down cleanly
trap 'kill -TERM $SERVER_PID 2>/dev/null' TERM INT

if [ "${SEED_MOCK:-false}" != "false" ]; then
    echo "[Server] SEED_MOCK=${SEED_MOCK} - waiting for port ${PORT:-5000}..."
    for _ in $(seq 1 50); do
        if (exec 3<>"/dev/tcp/127.0.0.1/${PORT:-5000}") 2>/dev/null; then
            exec 3>&- 3<&-
            break
        fi
        sleep 0.2
    done

    if [ "${SEED_MOCK}" = "always" ]; then
        DO_SEED=1
    elif [ -f /data/.mock_seeded ]; then
        echo "[Server] Mock data already seeded (marker), skip."
        DO_SEED=0
    elif sqlite3 "${DB_PATH:-/data/exam.db}" \
            "SELECT 1 FROM users WHERE username='student01' LIMIT 1;" | grep -q 1; then
        echo "[Server] Mock users already exist, skip seeding."
        DO_SEED=0
    else
        DO_SEED=1
    fi

    if [ "$DO_SEED" = "1" ]; then
        echo "[Server] Seeding mock data..."
        if SEED_HOST=127.0.0.1 SEED_PORT="${PORT:-5000}" python3 /app/data/seed_mock.py; then
            touch /data/.mock_seeded
        else
            echo "[Server] WARNING: seed_mock failed (non-fatal)"
        fi
    fi
fi

# import standardized question bank once per data volume; skip when the bank is
# already present (e.g. volume created before this feature existed)
if [ -f /app/data/question_bank.csv ] && [ ! -f /data/.bank_seeded ]; then
    echo "[Server] Waiting for port before question bank import..."
    for _ in $(seq 1 50); do
        if (exec 3<>"/dev/tcp/127.0.0.1/${PORT:-5000}") 2>/dev/null; then
            exec 3>&- 3<&-
            break
        fi
        sleep 0.2
    done
    COUNT=$(sqlite3 "${DB_PATH:-/data/exam.db}" "SELECT COUNT(*) FROM questions;" 2>/dev/null || echo 0)
    if [ "${COUNT:-0}" -gt 100 ]; then
        echo "[Server] Question bank already present (count=$COUNT), skip import."
        touch /data/.bank_seeded
    else
        echo "[Server] Importing standardized question bank..."
        if python3 /app/tools/import_bank.py --host 127.0.0.1 --port "${PORT:-5000}" \
                --admin-pass "${ADMIN_PASSWORD:-admin123}" --csv /app/data/question_bank.csv --no-verify; then
            touch /data/.bank_seeded
        else
            echo "[Server] WARNING: question bank import failed (non-fatal)"
        fi
    fi
fi

wait $SERVER_PID
