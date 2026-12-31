# Falco stays on the worker, so this takes time only once
ssh worker sudo bash -s <<'NODE'
set -e
case $(dpkg --print-architecture) in
  amd64) machine=x86_64 sum=b2e9961e51601095765c6c644329673e6af2f06c02357d0e77da0f680e4910da ;;
  arm64) machine=aarch64 sum=5bd79b879f07b605f02f57841c1b6dcda1604eb3da9aec80611ac52e9e3aa84f ;;
esac
mkdir -p /var/lib/kubedryrun/falco
cd /var/lib/kubedryrun/falco
file=falco-0.45.2-$machine
if ! sha256sum --check --status <<< "$sum  $file.tar.gz"; then
  curl -fsSL --retry 3 -O "https://download.falco.org/packages/bin/$machine/$file.tar.gz"
  sha256sum --check --quiet <<< "$sum  $file.tar.gz"
fi
tar -xzf "$file.tar.gz" -C / --no-same-owner --strip-components=1 "$file/usr/bin/falco" "$file/usr/share/falco" "$file/etc/falco"
NODE
