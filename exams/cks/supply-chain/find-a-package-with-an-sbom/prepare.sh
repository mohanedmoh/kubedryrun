# The tool bom, and the images as files. All of it stays on the host, so this takes time only once
machine=$(dpkg --print-architecture)
mkdir -p /var/lib/kubedryrun/warehouse
cd /var/lib/kubedryrun/warehouse || exit
case $machine in
  amd64) sum=cafd00b75a8df860fec54d19b9e24fb48556c0848d0abf9e40cd2eabb11a8710 ;;
  arm64) sum=921ad8ecd43b79b6f33122a6e85cb2a663e47b54007f08aceaf4e844a9c007cd ;;
esac
if ! sha256sum --check --status <<< "$sum  bom"; then
  curl -fsSL --retry 3 -o bom "https://github.com/kubernetes-sigs/bom/releases/download/v0.8.0/bom-$machine-linux"
  sha256sum --check --quiet <<< "$sum  bom"
fi
install -m 755 bom /usr/local/bin/bom

# containerd throws away the layers of an image after it has unpacked them.
# So every file is an image with a single layer, in the format of "docker save"
while read -r name image; do
  [ -f "$name.tar" ] && continue
  # Never the same folder twice, because containerd still knows a mount for a while after "unmount"
  work=$(mktemp -d -p .)
  mkdir "$work/root"
  ctr --namespace k8s.io images mount "docker.io/library/$image" "$work/root" > /dev/null
  tar -C "$work/root" -cf "$work/layer.tar" .
  ctr --namespace k8s.io images unmount --rm "$work/root" > /dev/null
  jq -n --arg machine "$machine" --arg sum "sha256:$(sha256sum < "$work/layer.tar" | cut -d ' ' -f 1)" \
    '{architecture: $machine, os: "linux", config: {}, rootfs: {type: "layers", diff_ids: [$sum]}}' > "$work/config.json"
  jq -n --arg image "$image" '[{Config: "config.json", RepoTags: [$image], Layers: ["layer.tar"]}]' > "$work/manifest.json"
  tar -C "$work" -cf new.tar manifest.json config.json layer.tar
  mv new.tar "$name.tar"
  rm -r "$work"
done <<'LIST'
front nginx:1.29-alpine
manual httpd:2.4-alpine
store redis:8-alpine
LIST
