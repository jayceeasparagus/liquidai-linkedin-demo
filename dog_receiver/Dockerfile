# Build only this project's image. The Go2 Docker template supplies this base
# image, including Python 3.8, CycloneDDS, and unitree_sdk2py.
FROM humble_desktop:test

ENV PYTHONNOUSERSITE=1
WORKDIR /opt/liquidai_go2_receiver
COPY go2_voice_receiver ./go2_voice_receiver
ENV PYTHONPATH=/opt/liquidai_go2_receiver

