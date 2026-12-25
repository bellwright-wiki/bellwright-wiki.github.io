FROM mcr.microsoft.com/devcontainers/base:alpine3.23

RUN apk add --no-cache \
    python3 \
    py3-pip \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install ruff==0.17.8

ENV PATH="/opt/venv/bin:${PATH}"