# Small image used by DockerRunner. Build: docker build -f docker/sandbox.Dockerfile -t refactor-verifier-sandbox .
FROM python:3.12-slim
RUN pip install --no-cache-dir pytest hypothesis
WORKDIR /work
