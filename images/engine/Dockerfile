# The engine: Python plus the programs it calls. The code itself is mounted from the repo.
ARG PYTHON
ARG DOCKER_CLI
ARG SHELLCHECK

FROM docker:${DOCKER_CLI}-cli AS docker
ARG KIND
ARG KIND_SHA256_AMD64
ARG KIND_SHA256_ARM64
RUN set -eu; \
    case $(uname -m) in \
      x86_64) arch=amd64 sum=$KIND_SHA256_AMD64 ;; \
      aarch64) arch=arm64 sum=$KIND_SHA256_ARM64 ;; \
    esac; \
    wget -qO /usr/local/bin/kind "https://github.com/kubernetes-sigs/kind/releases/download/$KIND/kind-linux-$arch"; \
    echo "$sum  /usr/local/bin/kind" | sha256sum -c -; \
    chmod +x /usr/local/bin/kind

FROM koalaman/shellcheck:${SHELLCHECK} AS shellcheck

FROM python:${PYTHON}-slim
COPY --from=docker /usr/local/bin/docker /usr/local/bin/kind /usr/local/bin/
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/
COPY --from=shellcheck /bin/shellcheck /usr/local/bin/
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir --root-user-action=ignore --disable-pip-version-check -r /tmp/requirements.txt
ENV PYTHONPATH=/repo/engine PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo
ENTRYPOINT ["python", "-m", "kubedryrun"]
