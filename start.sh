#!/usr/bin/env bash
# Frequency App Startup Script
#
# Usage:
#   ./start.sh              # Normal mode: 127.0.0.1:8000, no reload
#   ./start.sh --phone      # Phone mode: 0.0.0.0:8000, requires APP_INVITE_CODE != dev default
#   ./start.sh --help       # Show this help
#
# Phone mode requirements:
#   - APP_INVITE_CODE must be set in .env to a custom value (not "dev-invite-123")
#   - Prints LAN URL for phone access
#   - Refuses to start if APP_INVITE_CODE is default or unset in non-dev mode

set -euo pipefail

# Load .env if it exists
if [[ -f .env ]]; then
    set -a
    source .env
    set +a
fi

MODE="normal"
HOST="127.0.0.1"
PORT=8000
RELOAD=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --phone)
            MODE="phone"
            shift
            ;;
        --host)
            HOST="$2"
            shift 2
            ;;
        --port)
            PORT="$2"
            shift 2
            ;;
        --reload)
            RELOAD=true
            shift
            ;;
        --help|-h)
            echo "Frequency App Startup Script"
            echo ""
            echo "Usage:"
            echo "  ./start.sh              # Normal mode: 127.0.0.1:8000, no reload"
            echo "  ./start.sh --phone      # Phone mode: 0.0.0.0:8000, requires custom APP_INVITE_CODE"
            echo "  ./start.sh --reload     # Normal mode with auto-reload (dev)"
            echo "  ./start.sh --help       # Show this help"
            echo ""
            echo "Phone mode:"
            echo "  - Binds to 0.0.0.0 (all interfaces)"
            echo "  - Requires APP_INVITE_CODE in .env to be set to a custom value"
            echo "  - Refuses to start if APP_INVITE_CODE is default or unset"
            echo "  - Prints LAN URL for phone access"
            echo ""
            echo "Environment variables (from .env):"
            echo "  APP_INVITE_CODE  - Invite code for quick start (default: dev-invite-123)"
            echo "  IS_DEV_MODE      - If false, APP_INVITE_CODE must be custom (default: true)"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage"
            exit 1
            ;;
    esac
done

# Validate phone mode requirements
if [[ "$MODE" == "phone" ]]; then
    HOST="0.0.0.0"

    # Check APP_INVITE_CODE
    if [[ -z "${APP_INVITE_CODE:-}" ]] || [[ "${APP_INVITE_CODE}" == "dev-invite-123" ]]; then
        echo "ERROR: Phone mode requires APP_INVITE_CODE to be set to a custom value in .env"
        echo ""
        echo "Current APP_INVITE_CODE: ${APP_INVITE_CODE:-'(unset)'}"
        echo ""
        echo "Edit .env and set:"
        echo "  APP_INVITE_CODE=your-custom-invite-code-here"
        echo "  IS_DEV_MODE=false"
        echo ""
        echo "Then run ./start.sh --phone again"
        exit 1
    fi

    # Get LAN IP
    LAN_IP=$(ip route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}' || hostname -I | awk '{print $1}' || echo "YOUR_LAN_IP")
    echo "============================================"
    echo "  Frequency - Phone Mode"
    echo "============================================"
    echo ""
    echo "Starting server on http://$HOST:$PORT"
    echo ""
    echo "Open on your phone:"
    echo "  http://$LAN_IP:$PORT"
    echo ""
    echo "Invite code: $APP_INVITE_CODE"
    echo "============================================"
    echo ""
fi

# Build frontend if dist doesn't exist
if [[ ! -d frontend/dist ]]; then
    echo "Building frontend..."
    cd frontend && npm run build && cd ..
fi

# Start server
UVICORN_ARGS=(
    "freq_app.main:app"
    "--host" "$HOST"
    "--port" "$PORT"
)

if [[ "$RELOAD" == "true" ]]; then
    UVICORN_ARGS+=("--reload")
fi

# Run with uv for isolated env, or fall back to .venv
if command -v uv &> /dev/null; then
    uv run uvicorn "${UVICORN_ARGS[@]}"
else
    .venv/bin/uvicorn "${UVICORN_ARGS[@]}"
fi