#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec env PYTHONPATH=. python3 -u -m go2_voice_receiver.server --host 0.0.0.0 --port "${GO2_RECEIVER_PORT:-5006}" --interface "${GO2_ROBOT_INTERFACE:-ethrobot}"
