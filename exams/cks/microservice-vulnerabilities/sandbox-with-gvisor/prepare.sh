# gVisor stays on the worker, so this takes time only once
ssh worker sudo bash -s <<'NODE'
set -e
case $(dpkg --print-architecture) in
  amd64) machine=x86_64 sum=40cd313d09ae62d9b92e389b19686d29506768c5ac1b175b2a058f992e87cd37 ;;
  arm64) machine=aarch64 sum=01c854a7838273251ee803dcedcd4767c291a03cacec5b3b2f456bdab825d6b4 ;;
esac
file=gvisor-$machine.tar.bz2
mkdir -p /var/lib/kubedryrun/gvisor
cd /var/lib/kubedryrun/gvisor
if ! sha256sum --check --status <<< "$sum  $file"; then
  rm -rf programs
  curl -fsSL --retry 3 -O "https://github.com/google/gvisor/releases/download/release-20261230.0/$file"
  sha256sum --check --quiet <<< "$sum  $file"
fi
# The machine has no bzip2, but busybox has it. Without /dev/null, ctr would read the rest of this script
if [ ! -d programs ]; then
  mkdir -p unpacked
  ctr --namespace k8s.io run --rm --mount "type=bind,src=$PWD,dst=/work,options=rbind:rw" \
    docker.io/library/busybox:1.37 unpack-gvisor tar -xjf "/work/$file" -C /work/unpacked < /dev/null
  mv unpacked programs
fi
cp -r programs/. /usr/local/bin/
NODE
