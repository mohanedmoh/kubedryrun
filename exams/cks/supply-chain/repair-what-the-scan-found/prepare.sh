# KubeLinter stays on the host, so this takes time only once
machine=$(dpkg --print-architecture)
mkdir -p /var/lib/kubedryrun/kube-linter
cd /var/lib/kubedryrun/kube-linter || exit
case $machine in
  amd64) sum=1a6d8419b11971372971fdbc22682b684ebfb7cf1c39591662d1b6ca736c41df name=kube-linter-linux ;;
  arm64) sum=802e1b09eabd08f6f0a060a6b8ab2bf7bc7e6bf4f673bb2692303704c84b3e22 name=kube-linter-linux_arm64 ;;
esac
if ! sha256sum --check --status <<< "$sum  $name.tar.gz"; then
  curl -fsSL --retry 3 -O "https://github.com/stackrox/kube-linter/releases/download/v0.8.3/$name.tar.gz"
  sha256sum --check --quiet <<< "$sum  $name.tar.gz"
fi
tar -xzf "$name.tar.gz" -C /usr/local/bin --no-same-owner kube-linter
