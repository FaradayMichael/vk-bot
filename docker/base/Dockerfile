FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

ENV TZ=Etc/UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

WORKDIR /code

RUN apt update &&  \
    apt install -y --assume-yes postgresql-client-17 && \
    apt install -y git curl ca-certificates unzip xz-utils && \
    apt-get install libgeos-dev -y

# deno — JS runtime, необходимый yt-dlp для решения JS-challenge YouTube (PO tokens).
# Без него yt-dlp не может сгенерировать proof-of-origin и ловит "Sign in to confirm you're not a bot".
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh && \
    deno --version

# Самый актуальный статический ffmpeg (свежее, чем версия из apt-репозитория Debian).
# Берётся latest-релиз FFmpeg-Builds на GitHub — не привязан к конкретной версии.
RUN mkdir -p /opt/ffmpeg-src && \
    curl -fsSL "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz" -o /tmp/ffmpeg.tar.xz && \
    tar -xJf /tmp/ffmpeg.tar.xz -C /opt/ffmpeg-src && \
    install -m 755 /opt/ffmpeg-src/*/bin/ffmpeg /usr/local/bin/ffmpeg && \
    install -m 755 /opt/ffmpeg-src/*/bin/ffprobe /usr/local/bin/ffprobe && \
    rm -rf /opt/ffmpeg-src /tmp/ffmpeg.tar.xz && \
    ffmpeg -version

COPY requirements requirements

COPY requirements/base.txt requirements/base.txt
COPY requirements/tests.txt requirements/tests.txt

RUN pip3 install --upgrade pip
RUN pip3 install setuptools==81.0.0
RUN pip3 install -r requirements/base.txt