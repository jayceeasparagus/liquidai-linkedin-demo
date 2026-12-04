# Isolated Go2 receiver

This directory is the dog-side portion of the typed LiquidAI demo. It follows the
[Go2 Docker template](https://github.com/AICPS/go2_docker): a separate project
image, host networking, host IPC, and `ethrobot` for the Unitree SDK. It does
not install a service or alter any existing container or project.

## Copy and build on the dog

The dog's documented login is `unitree@192.168.50.111`. From the dog, create
your own project directory and clone this repo if it is not already there:

```sh
mkdir -p ~/projects
git clone https://github.com/jayceeasparagus/liquidai-linkedin-demo.git ~/projects/liquidai-linkedin-demo
cd ~/projects/liquidai-linkedin-demo/dog_receiver
docker build -t liquidai-go2-receiver:latest .
```

This Dockerfile uses the Go2 template's existing `humble_desktop:test` image as
its base. It creates a new image tag for this project and copies only this
receiver code. If that base image is absent, build it from the Go2 Docker
template before building this receiver image.

## Manual launch

Start a foreground receiver in mock mode:

```sh
cd ~/projects/liquidai-linkedin-demo/dog_receiver
sh ./run_receiver.sh
```

To allow physical commands, explicitly select the Unitree backend:

```sh
GO2_RECEIVER_BACKEND=unitree sh ./run_receiver.sh
```

Both modes listen on TCP port 5006. Stop with Ctrl+C. The receiver validates
every request and replies after each action finishes. The board client waits
for each reply before sending the next action. On failure, the board cancels
remaining actions and sends stop. The current limits are 0.5–5 m at 0.5 m/s,
turns above 0 through 360 degrees, and the `greet` emote.

If the base image lacks the Unitree SDK, use the full Go2 Docker template to
build `humble_desktop:test`; this project's image does not modify that base.
