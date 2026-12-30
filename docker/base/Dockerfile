FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

ENV TZ=Etc/UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

WORKDIR /code

RUN apt update &&  \
    apt install -y --assume-yes postgresql-client-17 && \
    apt install -y git curl ca-certificates unzip && \
    apt-get install libgeos-dev ffmpeg -y

# deno — JS runtime, необходимый yt-dlp для решения JS-challenge YouTube (PO tokens).
# Без него yt-dlp не может сгенерировать proof-of-origin и ловит "Sign in to confirm you're not a bot".
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh && \
    deno --version

COPY requirements requirements

COPY requirements/base.txt requirements/base.txt
COPY requirements/tests.txt requirements/tests.txt

RUN pip3 install --upgrade pip
RUN pip3 install setuptools==81.0.0
RUN pip3 install -r requirements/base.txt