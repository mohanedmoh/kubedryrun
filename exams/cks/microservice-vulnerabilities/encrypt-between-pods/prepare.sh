# istioctl and the images of Istio stay on the machines, so this takes time only once
machine=$(dpkg --print-architecture)
case $machine in
  amd64) sum=c227513cc33f90c84c303d50642eee987c3a9081a1a07ed8a989625503abc9e1 ;;
  arm64) sum=6c264cd9f87c89d41caedaa42b36159ceebe7d41d8110ff140779311042258db ;;
esac
file=istioctl-1.32.2-linux-$machine.tar.gz
pilot=docker.io/istio/pilot:1.32.2@sha256:4e01f68ed6978eb34384c30799a748f6b27f69201cb66e949e1dfef4486bcd9d
proxy=docker.io/istio/proxyv2:1.32.2@sha256:70a3c7ecfb675488d3466bcca2e0ed9594aafc46b487ac76e209f37ca3214024
mkdir -p /var/lib/kubedryrun/istio
cd /var/lib/kubedryrun/istio || exit
if ! sha256sum --check --status <<< "$sum  $file"; then
  curl -fsSL --retry 3 -O "https://github.com/istio/istio/releases/download/1.32.2/$file"
  sha256sum --check --quiet <<< "$sum  $file"
fi
tar -xzf "$file" -C /usr/local/bin --no-same-owner istioctl
for image in "$pilot" "$proxy"; do
  ssh worker sudo crictl inspecti -q "$image" > /dev/null 2>&1 || ssh worker sudo crictl pull "$image"
done
# Smaller requests than usual, because this is a small cluster
istioctl install --skip-confirmation --set profile=minimal \
  --set values.pilot.image="$pilot" --set values.pilot.resources.requests.cpu=50m --set values.pilot.resources.requests.memory=128Mi \
  --set values.global.proxy.image="$proxy" --set values.global.proxy_init.image="$proxy" \
  --set values.global.proxy.resources.requests.cpu=10m --set values.global.proxy.resources.requests.memory=40Mi
