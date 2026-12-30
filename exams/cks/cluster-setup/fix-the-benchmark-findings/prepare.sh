# kube-bench stays on the host, so this takes time only once
machine=$(dpkg --print-architecture)
mkdir -p /var/lib/kubedryrun/kube-bench
cd /var/lib/kubedryrun/kube-bench || exit
case $machine in
  amd64) sum=6cdba6e4a191beca209270b4ff8d4f49405a865532b648f29c3b97ab110567ff ;;
  arm64) sum=e711180a24be81e69dc6f18ca3f8ebeac2614b78696ffe26887d923b66a232c0 ;;
esac
file=kube-bench_0.17.0_linux_$machine.tar.gz
if ! sha256sum --check --status <<< "$sum  $file"; then
  curl -fsSL --retry 3 -O "https://github.com/aquasecurity/kube-bench/releases/download/v0.17.0/$file"
  sha256sum --check --quiet <<< "$sum  $file"
fi
tar -xzf "$file" -C /usr/local/bin --no-same-owner kube-bench
mkdir -p /etc/kube-bench
tar -xzf "$file" -C /etc/kube-bench --no-same-owner cfg
