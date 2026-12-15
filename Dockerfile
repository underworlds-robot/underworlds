# underworlds (Lemaignan et al., "UNDERWORLDS: Cascading Situation Assessment
# for Robots", IROS 2018) - replication image.
#
# Ubuntu 18.04 / Python 3.6 (the era of the code: Travis CI used Python 3.6 and
# grpcio 1.4.0, the gRPC "beta" API that underworlds still uses). Installs the
# Python library, server and tools, the C++ client library (libuwds, built
# against Ubuntu 18.04's protobuf 3.0 / gRPC 1.3, matching the committed
# *.pb.cc files).
#
# Build:
#   docker build -t underworlds:demo .
# Run the demo (headless, self-terminating, CPU only):
#   docker run --rm underworlds:demo
# The demo (docker/run_demo.sh) runs the upstream Python unit tests (all
# suites, including the OpenGL visibility test under Xvfb), a check that the
# C++ libuwds library loads, and a cascading-worlds example
# (docker/cascade_demo.py); it ends with "[demo] RESULT: PASS" or
# "[demo] RESULT: FAIL". Logs go to $UWDS_OUT (default: a mktemp directory).
FROM ubuntu:18.04

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip python3-setuptools python3-wheel \
        python3-numpy python3-opengl \
        python3-argcomplete \
        xvfb libgl1-mesa-dri libglu1-mesa git zlib1g-dev ca-certificates \
        build-essential cmake pkg-config libboost-dev libopencv-core-dev \
        libprotobuf-dev protobuf-compiler libgrpc++-dev \
    && rm -rf /var/lib/apt/lists/*

# grpcio 1.4.0 as pinned by the upstream CI (.travis.yml): newer releases
# break the beta API / load balancing used by underworlds. protobuf 3.5 is the
# release of the generated underworlds_pb2.py era; pygame (used by the
# visibility monitor for its offscreen GL context) is not packaged in 18.04.
RUN python3 -m pip install --no-cache-dir "grpcio==1.4.0" "protobuf==3.5.2" "pygame==1.9.6"

# assimp + pyassimp from source, as upstream CI did (.travis.bash builds
# assimp master): the assimp 4.1 packaged in 18.04 mis-imports Blender child
# objects (the "_face" orientation markers of testing/res/spatial.blend come
# out duplicated and one is lost), while assimp 5.x changed material keys and
# camera conventions. Pinned to the master commit of 2018-06-29 (underworlds
# 0.3.0 was released in May 2018).
ARG ASSIMP_COMMIT=1feb0d1c60319110dc9364aa65f95e41e1e31487
RUN mkdir /tmp/assimp && cd /tmp/assimp \
    && git init -q && git remote add origin https://github.com/assimp/assimp.git \
    && git fetch -q --depth 1 origin ${ASSIMP_COMMIT} && git checkout -q FETCH_HEAD \
    && mkdir build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local \
        -DASSIMP_BUILD_TESTS=OFF -DASSIMP_BUILD_ASSIMP_TOOLS=OFF \
    && make -j3 && make install && ldconfig \
    && mkdir -p /tmp/assimp/lib \
    && cd /tmp/assimp/port/PyAssimp && python3 -m pip install --no-cache-dir . \
    && rm -rf /tmp/assimp

COPY . /opt/underworlds
WORKDIR /opt/underworlds

RUN python3 -m pip install --no-cache-dir --no-deps .

# CMakeLists.txt uses find_package(OpenCV): in 18.04 the CMake config files
# are only shipped by the full libopencv-dev
RUN apt-get update && apt-get install -y --no-install-recommends libopencv-dev \
    && rm -rf /var/lib/apt/lists/*

# Only the libuwds shared library compiles: the C++ example client
# (uwds_test) and the gtest suite (testing/cpp) use an unfinished public API
# (uwds::Node, NODELOCK and the Scene class are not declared in uwds.hpp).
RUN mkdir -p build && cd build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local -DENABLE_TESTS=OFF \
    && make -j3 uwds \
    && install -m 644 libuwds.so /usr/local/lib/ && ldconfig

RUN useradd -m -u 1000 uwds && chown -R uwds:uwds /opt/underworlds
USER uwds

CMD ["bash", "/opt/underworlds/docker/run_demo.sh"]
