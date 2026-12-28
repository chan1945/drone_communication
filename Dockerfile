FROM ubuntu:24.04 AS build
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates git build-essential meson ninja-build pkg-config cmake \
    libasio-dev libtinyxml2-dev libssl-dev libyaml-cpp-dev
RUN git clone https://github.com/mavlink-router/mavlink-router.git /router && \
    cd /router && git checkout 5e38c7a32391a1ba75cde05c61825257ad617411 && \
    git submodule update --init --recursive && \
    meson setup build --buildtype=release -Dsystemdsystemunitdir=/usr/lib/systemd/system && \
    ninja -C build -j2 install
RUN git clone --depth 1 --branch v2.4.3 https://github.com/eProsima/Micro-XRCE-DDS-Agent.git /agent && \
    cmake -S /agent -B /agent/build -DCMAKE_BUILD_TYPE=Release && \
    CMAKE_BUILD_PARALLEL_LEVEL=16 cmake --build /agent/build && cmake --install /agent/build

FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 libtinyxml2-10 libssl3t64 libyaml-cpp0.8 && rm -rf /var/lib/apt/lists/*
COPY --from=build /usr/bin/mavlink-routerd /usr/bin/
COPY --from=build /usr/local/ /usr/local/
RUN ldconfig && command -v mavlink-routerd && command -v MicroXRCEAgent && \
    ldd /usr/local/bin/MicroXRCEAgent > /tmp/deps && ! grep -q "not found" /tmp/deps
COPY supervisor.py /opt/supervisor.py
ENTRYPOINT ["python3", "-u", "/opt/supervisor.py"]
