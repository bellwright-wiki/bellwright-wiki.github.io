FROM mcr.microsoft.com/devcontainers/base:alpine

RUN apk add --no-cache \
    python3 \
    py3-pip \
    py3-yaml \
    py3-virtualenv \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install ruff==0.17.8

ENV PATH="/opt/venv/bin:${PATH}"