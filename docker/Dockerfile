FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq libgomp1 curl >/dev/null && \
    pip install -q --no-cache-dir torch==2.9.0 torchvision==0.24.0 --index-url https://download.pytorch.org/whl/cpu
ARG L
RUN mkdir /l && curl -sL https://github.com/ggml-org/llama.cpp/releases/download/b10752/llama-b10752-bin-ubuntu-$L.tar.gz | tar xz -C /l && ln -s $(find /l -name llama-bench) /usr/local/bin/llama-bench
COPY inside.py /inside.py
