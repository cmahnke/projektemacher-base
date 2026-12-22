FROM node:22-alpine AS fonts

COPY ./fonts /fonts
COPY ./scripts /scripts
COPY ./static /static

RUN apk add bash && \
    /scripts/fonts.sh

FROM ghcr.io/cmahnke/font-action:latest AS converter

COPY --from=fonts /static/fonts /build/static/fonts
COPY ./scripts /build/scripts

WORKDIR /build

RUN apk add bash sudo && \
    FONT_CONVERT_CMD=/usr/local/bin/woff2_decompress ./scripts/github/setup-system-fonts.sh

FROM ubuntu:26.04

COPY --from=converter /usr/local/share/fonts/* /usr/local/share/fonts/.
COPY ./scripts /build/scripts

ENV RUN_DEPS="curl ca-certificates fontconfig"
ENV BUILD_DEPS="build-essential git file software-properties-common procps sudo libpng-dev libjpeg-dev libwebp-dev libtiff-dev libfreetype6-dev librsvg2-dev libopenexr-dev libheif-dev libxml2-dev"
ENV DEBIAN_FRONTEND=noninteractive
ENV SUDO_FORCE_REMOVE=yes
ARG IM_GIT_REPO="https://github.com/ImageMagick/ImageMagick.git"
ARG IM_GIT_TAG=7.1.2-30
ARG LIBULTRAHDR_GIT_REPO="https://github.com/google/libultrahdr.git"
ARG LIBULTRAHDR_GIT_TAG=v2.0.1

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends $BUILD_DEPS $RUN_DEPS && \
    add-apt-repository ppa:inkscape.dev/stable && \
    apt-get update && apt-get install -y --no-install-recommends inkscape ghostscript libvips-tools && \
    fc-cache -f -v && fc-list && \
    git config --global advice.detachedHead false && \
    ./scripts/github/setup-xslt.sh && \
    ./scripts/github/jxl-0.12.0.sh

RUN git clone --depth 1 --branch $LIBULTRAHDR_GIT_TAG $LIBULTRAHDR_GIT_REPO && \
    cd libultrahdr && \
    mkdir -p build && cd build && \
    cmake -G "Unix Makefiles" -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DUHDR_BUILD_EXAMPLES=1 -DUHDR_ENABLE_INSTALL=1 -DUHDR_BUILD_TESTS=0 -DUHDR_WRITE_XMP=on -DUHDR_MAX_DIMENSION=32768 -DCMAKE_INSTALL_PREFIX=/usr ../ && \
    make && make install && \
    cp ultrahdr_app /usr/bin/ && \
    cd ../.. && \
# ImageMagick
    git clone --depth 1 --branch $IM_GIT_TAG $IM_GIT_REPO && \
    cd ImageMagick && \
    ./configure --with-uhdr=yes --with-webp=yes --with-jpeg=yes --with-jxl=yes --with-openexr=yes	--with-xml=yes --with-zip=yes --with-zlib=yes --enable-hdri=yes --with-freetype=yes --with-tiff=yes --prefix=/usr && \
    make && make install

RUN /root/.cache && \
    rm -r -f /scripts /build && \
    apt-get remove -y $BUILD_DEPS && \
    apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/*
