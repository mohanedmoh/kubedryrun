#!/bin/sh
# Proves questions in a network that has a proxy as its only way out: first a usual proxy with a password, and then one
# that replaces the certificates of websites. It removes your clusters at the start and at the end.
#   engine/tests/proxy/run.sh [name...]
set -eu

repo=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
proxy=kubedryrun-proxy
address="http://me:100%25right@$proxy:3128"
[ $# -gt 0 ] || set -- allow-frontend-only build-small-image repair-what-the-scan-found

"$repo/dryrun" down
work=$(mktemp -d)
trap '"$repo/dryrun" down; rm -r "$work"' EXIT # that removes the proxy and the network too

# kind takes the network that is there. Its containers send what is for other networks to an address that nobody has
docker network create --subnet 172.30.231.0/24 --gateway 172.30.231.1 \
  --aux-address DefaultGatewayIPv4=172.30.231.2 kubedryrun >/dev/null
if docker run --rm --network kubedryrun busybox:1.37 wget -q -T 5 -O /dev/null http://registry.k8s.io; then
  echo "The network is open, so this would prove nothing"
  exit 1
fi

# start_proxy [options of mitmdump...]
start_proxy() {
  docker rm -f $proxy >/dev/null 2>&1 || true
  docker run -d --name $proxy -e PYTHONUNBUFFERED=1 \
    mitmproxy/mitmproxy:12.3.2@sha256:1287b9c8624fb66542863408db36775f990404ad3963df85557ad430057e7687 \
    mitmdump --listen-port 3128 --proxyauth 'me:100%right' "$@" >/dev/null
  docker network connect kubedryrun $proxy
  until docker exec $proxy cat /home/mitmproxy/.mitmproxy/mitmproxy-ca-cert.pem >"$work/company.pem" 2>/dev/null; do sleep 1; done
}

prove() {
  HTTP_PROXY=$address HTTPS_PROXY=$address "$repo/dryrun" test "$@"
  docker logs $proxy >"$work/log" 2>&1
  grep -q 'server connect' "$work/log" || { echo "Nothing went through the proxy"; exit 1; }
  if grep -E 'server connect ([^ ]*(localhost|\.svc|-control-plane|-worker)|10\.|127\.|172\.30\.)' "$work/log"; then
    echo "This belongs to the cluster, and went to the proxy"
    exit 1
  fi
}

start_proxy --ignore-hosts '.*'
prove "$@"

start_proxy
export KUBEDRYRUN_CA="$work/company.pem"
prove "$@"
echo "The questions are proven behind both proxies."
