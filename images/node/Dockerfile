# A kind node that is also the machine learners log in to: sshd, a user, and the tools of the exam.
ARG NODE_IMAGE
FROM ${NODE_IMAGE}
ARG HELM
ARG HELM_SHA256_AMD64
ARG HELM_SHA256_ARM64
ARG YQ
ARG YQ_SHA256_AMD64
ARG YQ_SHA256_ARM64

# The base image leaves out all man pages, so the tools it already has are installed again.
RUN set -eu; \
    export DEBIAN_FRONTEND=noninteractive; \
    sed -i '\|/usr/share/man|d' /etc/dpkg/dpkg.cfg.d/docker; \
    apt-get update -q; \
    apt-get install -yq --no-install-recommends \
      bash-completion less man-db manpages nano openssh-server sudo vim wget \
      crun passt podman uidmap; \
    apt-get install -yq --no-install-recommends --reinstall \
      bash coreutils curl findutils grep jq sed; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*.deb /var/log/apt /var/log/dpkg.log

RUN set -eu; \
    arch=$(dpkg --print-architecture); \
    case $arch in \
      amd64) helm=$HELM_SHA256_AMD64 yq=$YQ_SHA256_AMD64 ;; \
      arm64) helm=$HELM_SHA256_ARM64 yq=$YQ_SHA256_ARM64 ;; \
    esac; \
    curl -fsSL -o /tmp/helm.tgz "https://get.helm.sh/helm-$HELM-linux-$arch.tar.gz"; \
    curl -fsSL -o /usr/local/bin/yq "https://github.com/mikefarah/yq/releases/download/$YQ/yq_linux_$arch"; \
    printf '%s  %s\n' "$helm" /tmp/helm.tgz "$yq" /usr/local/bin/yq | sha256sum -c -; \
    tar -xzf /tmp/helm.tgz -C /usr/local/bin --strip-components=1 "linux-$arch/helm"; \
    rm /tmp/helm.tgz; \
    chmod 755 /usr/local/bin/yq /usr/local/bin/helm; \
    for tool in kubectl helm; do $tool completion bash > /usr/share/bash-completion/completions/$tool; done

COPY files/ /tmp/files/

# - The files are copied without their modes. Those depend on the settings of whoever cloned the repo,
#   and sshd refuses to work when others may write to /etc/ssh.
# - podman brings a network setup that the first Pods could pick up instead of kind's.
# - ssh keys are made at the first start, so the image contains no private key.
RUN set -eu; \
    cp -r --no-preserve=mode,ownership /tmp/files/. /; \
    rm -r /tmp/files; \
    printf '\n[plugins."io.containerd.grpc.v1.cri".registry]\n  config_path = "/etc/containerd/certs.d"\n' \
      >> /etc/containerd/config.toml; \
    rm -f /etc/cni/net.d/* /etc/ssh/ssh_host_*; \
    chmod 440 /etc/sudoers.d/candidate; \
    useradd --create-home --shell /bin/bash candidate; \
    cp /etc/skel/.bashrc /etc/skel/.vimrc /root/; \
    rm -f /etc/update-motd.d/*; \
    : > /etc/motd; \
    install -d -o candidate -g candidate /var/lib/candidate; \
    systemctl enable ssh.service; \
    systemctl disable podman.service podman.socket podman-auto-update.timer \
      podman-restart.service podman-clean-transient.service; \
    systemctl mask apt-daily.timer apt-daily-upgrade.timer dpkg-db-backup.timer man-db.timer
