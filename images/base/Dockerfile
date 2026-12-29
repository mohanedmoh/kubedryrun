# The machine on which an exam starts: a terminal for the browser, and ssh to the hosts.
# It has no kubectl, as in the real exam.
FROM debian:trixie-slim
ARG TTYD
ARG TTYD_SHA256_AMD64
ARG TTYD_SHA256_ARM64

RUN set -eu; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update -q; \
    apt-get install -yq --no-install-recommends ca-certificates curl dtach less nano openssh-client vim-tiny; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*.deb; \
    case $(dpkg --print-architecture) in \
      amd64) arch=x86_64 sum=$TTYD_SHA256_AMD64 ;; \
      arm64) arch=aarch64 sum=$TTYD_SHA256_ARM64 ;; \
    esac; \
    curl -fsSL -o /usr/local/bin/ttyd "https://github.com/tsl0922/ttyd/releases/download/$TTYD/ttyd.$arch"; \
    echo "$sum  /usr/local/bin/ttyd" | sha256sum -c -; \
    chmod 755 /usr/local/bin/ttyd; \
    useradd --create-home --shell /bin/bash candidate; \
    install -d -m 700 -o candidate -g candidate /home/candidate/.ssh; \
    printf '%s\n' \
      'Host *' \
      '  HostName kubedryrun-%h-control-plane' \
      '  User candidate' \
      '  StrictHostKeyChecking no' \
      '  UserKnownHostsFile /dev/null' \
      '  LogLevel ERROR' > /etc/ssh/ssh_config.d/kubedryrun.conf

USER candidate
WORKDIR /home/candidate
