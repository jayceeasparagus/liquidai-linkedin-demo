#!/bin/sh
# Starts one foreground receiver container. Ctrl+C stops it; no service is installed.
set -eu
IMAGE="${GO2_RECEIVER_IMAGE:-liquidai-go2-receiver:latest}"
BACKEND="${GO2_RECEIVER_BACKEND:-mock}"
INTERFACE="${GO2_ROBOT_INTERFACE:-ethrobot}"
PORT="${GO2_RECEIVER_PORT:-5006}"

exec docker run --rm -it \
    --network host --ipc host \
    --user "$(id -u):$(id -g)" \
    --group-add 44 --group-add 103 \
    -e HOME=/tmp \
    -e GO2_RECEIVER_BACKEND="$BACKEND" \
    -e GO2_RECEIVER_TOKEN="${GO2_RECEIVER_TOKEN:-}" \
    -e PYTHONNOUSERSITE=1 \
    -e PYTHONDONTWRITEBYTECODE=1 \
    "$IMAGE" \
    python3 -u -m go2_voice_receiver.server \
        --host 0.0.0.0 --port "$PORT" --interface "$INTERFACE"
