#!/usr/bin/env bash
set -euo pipefail

echo "=== Building AgTrade v0.3 ==="
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/dist"
rm -rf "$DIST"

echo "--- Building frontend ---"
cd "$ROOT/frontend"
npm ci --silent
npm run build

echo "--- Copying files ---"
cd "$ROOT"
mkdir -p "$DIST"/{backend,agtrade,data,logs}

cp -r frontend/dist "$DIST/frontend"
cp -r backend/main.py backend/requirements.txt "$DIST/backend/"
cp -r agtrade "$DIST/"
cp -r .env.example requirements.txt pyproject.toml "$DIST/"
cp docker-compose.yml "$DIST/"

# Create startup scripts
cat > "$DIST/start.sh" << 'SCRIPT'
#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "Starting AgTrade..."
[ ! -f .env ] && cp .env.example .env
pip install -q -r requirements.txt 2>/dev/null
cd backend && python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
SCRIPT
chmod +x "$DIST/start.sh"

echo "--- Creating archive ---"
cd "$ROOT"
tar -czf "agtrade-v0.3.tar.gz" -C dist .
zip -r "agtrade-v0.3.zip" dist/ >/dev/null 2>&1
echo "=== Done ==="
echo "  dist/agtrade-v0.3.tar.gz"
echo "  dist/agtrade-v0.3.zip"
