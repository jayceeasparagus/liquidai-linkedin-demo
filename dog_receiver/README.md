# Isolated Go2 receiver

This is a standalone copy for the LinkedIn style demo. Launch it manually on the dog; no service or container setup is required. It binds port 5006 and defaults to the mock backend. The physical backend must be enabled explicitly with `GO2_RECEIVER_BACKEND=unitree`.

Limits: walk 0.5–5 m at exactly 0.5 m/s, turn >0–360 degrees, greet only. The receiver validates each request independently. This receiver speaks protocol v1 and returns only after the requested movement finishes.

Run mock mode with `./run_host.sh`. Physical mode requires the Unitree SDK2 Python package and `GO2_RECEIVER_BACKEND=unitree`. No service is installed.
