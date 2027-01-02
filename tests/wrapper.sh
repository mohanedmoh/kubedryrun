#!/bin/sh
# Tests ./dryrun with a fake docker that writes down what it is asked to do.
# Needs no Docker:  sh tests/wrapper.sh
set -u

here=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/dryrun-test.XXXXXX")
trap 'rm -r "$tmp"' EXIT
failed=0

# A copy of the repo in a folder with a space in its name, and a PATH without the real docker.
repo="$tmp/my repo"
mkdir "$repo" "$tmp/tools" "$tmp/docker"
cp -R "$here/dryrun" "$here/versions.env" "$here/images" "$repo/"
: > "$repo/images.lock"
for tool in sh cat cksum cut dirname grep id printf pwd sed tr; do
  path=$(command -v "$tool") && [ -x "$path" ] && ln -s "$path" "$tmp/tools/$tool"
done

cat > "$tmp/docker/docker" <<'FAKE'
#!/bin/sh
{ printf 'docker'; for a in "$@"; do printf ' [%s]' "$a"; done; printf '\n'; } >> "$LOG"
case "$1 ${2:-}" in
  "version "*)       [ -z "${DOWN:-}" ] || { echo "Cannot connect to the Docker daemon" >&2; exit 1; } ;;
  "info "*)          case "$*" in *OperatingSystem*) echo "Docker ${SYSTEM:-Engine}" ;; *) echo "${SECURITY:-[name=seccomp]}" ;; esac ;;
  "context inspect") echo "unix:///run/user/1000/docker.sock" ;;
  "image inspect")   [ "${IMAGE:-there}" = there ] ;;
  "ps "*)            [ "${RUNNING:-}" ] && echo 0123456789ab; true ;;
  "build "*)         echo "docker: ${HTTPS_PROXY:-} steps: ${https_proxy:-}" >&2; case "$*" in *" -f -"*) cat >> "$LOG" ;; esac; [ "${BUILD:-works}" = works ] ;;
  "pull "*)          [ "${PULL:-}" = works ] ;;
  "run "*)           echo "proxies: ${HTTP_PROXY:-} ${HTTPS_PROXY:-} ${NO_PROXY:-}"; exit "${EXIT:-0}" ;;
esac
FAKE
cat > "$tmp/docker/uname" <<'FAKE'
#!/bin/sh
echo "${UNAME:-Linux}"
FAKE
chmod +x "$tmp/docker/docker" "$tmp/docker/uname"

# dry <settings for the fake docker> -- <arguments>: sets $out, $code and $log
dry() {
  LOG="$tmp/log"; : > "$LOG"
  settings="LOG=$LOG PATH=$tmp/docker:$tmp/tools"
  while [ "$1" != -- ]; do settings="$settings $1"; shift; done; shift
  # shellcheck disable=SC2086
  out=$(cd / && env -i $settings "$repo/dryrun" "$@" 2>&1 </dev/null); code=$?
  log=$(cat "$LOG")
}
test_that() { name=$1; }
problem() { failed=$((failed + 1)); printf 'FAIL  %s: %s\n' "$name" "$1"; }
has()  { case "$2" in *"$1"*) ;; *) problem "expected '$1' in: $2" ;; esac; }
hasnt() { case "$2" in *"$1"*) problem "did not expect '$1' in: $2" ;; esac; }
is()   { [ "$1" = "$2" ] || problem "expected '$1', got '$2'"; }

test_that "a missing docker gives one clear sentence"
LOG="$tmp/log"; out=$(env -i PATH="$tmp/tools" "$repo/dryrun" lint 2>&1); code=$?
is 1 "$code"; has "needs Docker" "$out"; is 1 "$(printf '%s\n' "$out" | grep -c .)"

test_that "a stopped docker gives one clear sentence"
dry DOWN=yes -- lint
is 1 "$code"; has "does not answer" "$out"; has "Cannot connect" "$out"; is 1 "$(printf '%s\n' "$out" | grep -c .)"; hasnt "[run]" "$log"

test_that "it finds the repo from another folder, also with a space in the path"
dry -- lint one "two words"
is 0 "$code"; has "[$repo:/repo]" "$log"; has "[lint] [one] [two words]" "$log"

test_that "quick commands get no docker socket, no network, and run as the user"
for c in new lint list progress unit; do
  dry -- "$c"
  hasnt docker.sock "$log"; has "[--network] [none]" "$log"; has "[--user] [$(id -u):$(id -g)]" "$log"
done

test_that "no command at all is treated like a quick one"
dry --
hasnt docker.sock "$log"; is 0 "$code"

test_that "commands that need clusters get the socket and a fixed name"
for c in test try reset exam down "unit --cluster"; do
  # shellcheck disable=SC2086
  dry -- $c
  has "[/var/run/docker.sock:/var/run/docker.sock]" "$log"; has "[--name] [kubedryrun-engine]" "$log"; hasnt "[--user]" "$log"
done

test_that "only the page gets a port, and only this machine can reach it"
dry -- exam
has "[-p] [127.0.0.1::8000]" "$log"
dry -- try some-task --browser
has "[-p] [127.0.0.1::8000]" "$log"
dry -- try some-task
hasnt "[-p]" "$log"
dry -- test
hasnt "[-p]" "$log"

test_that "without a terminal nothing can ask for input"
dry -- test
hasnt "[-it]" "$log"; hasnt "[-i]" "$log"; hasnt "[-t]" "$log"

test_that "the exit code is passed on"
dry EXIT=3 -- test
is 3 "$code"

test_that "the image is only built when it is not there"
dry -- lint
hasnt "[build]" "$log"
dry IMAGE=missing -- lint
has "[build]" "$log"; has "[KIND=v" "$log"; has "[run]" "$log"

test_that "without a recorded digest nothing is downloaded, whatever the registry has"
dry IMAGE=missing PULL=works -- lint
hasnt "[pull]" "$log"; has "[build]" "$log"

test_that "a ready-made image is downloaded by its digest, and then nothing is built"
dry -- lint; wanted=$(printf '%s\n' "$log" | sed -n 's/.*\[inspect\] \[\(kubedryrun-engine:[0-9]*\)\]/\1/p')
echo "$wanted sha256:0123" >> "$repo/images.lock"
dry IMAGE=missing PULL=works -- lint
is 0 "$code"; has "[pull] [-q] [ghcr.io/mohanedmoh/kubedryrun-engine@sha256:0123]" "$log"; hasnt "[build]" "$log"; has "[run]" "$log"
has "docker [tag] [ghcr.io/mohanedmoh/kubedryrun-engine@sha256:0123] [$wanted]" "$log"

test_that "if the download fails, it is built"
dry IMAGE=missing -- lint
has "[pull]" "$log"; has "[build]" "$log"; has "[run]" "$log"

test_that "nothing is downloaded when the image is there"
dry -- lint
hasnt "[pull]" "$log"

test_that "a failed build is reported and nothing is started"
dry IMAGE=missing BUILD=fails -- lint
is 1 "$code"; has "could not be built" "$out"; hasnt "[run]" "$log"

test_that "the image name changes with the versions"
dry -- lint; before=$(printf '%s\n' "$log" | grep 'image\] \[inspect')
echo 'EXTRA=1' >> "$repo/versions.env"
dry -- lint; after=$(printf '%s\n' "$log" | grep 'image\] \[inspect')
[ "$before" != "$after" ] || problem "still the same image: $after"

test_that "a second one is refused while the first is running"
dry RUNNING=yes -- test
is 1 "$code"; has "already running" "$out"; hasnt "[run]" "$log"

test_that "reset goes to the one that is running"
dry RUNNING=yes -- reset some-task
is 0 "$code"; has "docker [exec]" "$log"; has "[kubedryrun-engine]" "$log"; has "[reset] [some-task]" "$log"; hasnt "[run]" "$log"

test_that "quick commands work while another one is running"
dry RUNNING=yes -- lint
is 0 "$code"; has "[run]" "$log"

test_that "rootless docker: its own socket, and root in the container is the user"
dry "SECURITY=[name=rootless]" -- test
has "[/run/user/1000/docker.sock:/var/run/docker.sock]" "$log"
dry "SECURITY=[name=rootless]" -- lint
has "[--user] [0:0]" "$log"

test_that "without a proxy and a certificate nothing is passed on"
for empty in "" "HTTP_PROXY= https_proxy= KUBEDRYRUN_CA=" "NO_PROXY=intern.example"; do
  # shellcheck disable=SC2086
  dry IMAGE=missing $empty -- test
  hasnt _PROXY "$log"; hasnt _proxy "$log"; hasnt certificates "$log"; hasnt "[-f]" "$log"
done

test_that "commands that need clusters get the proxy, and nobody can read its password in a list of processes"
dry HTTP_PROXY=http://proxy:3128 https_proxy=http://me:secret@proxy:3129 no_proxy=intern.example -- test
for setting in HTTP_PROXY HTTPS_PROXY NO_PROXY; do has "[-e] [$setting]" "$log"; done
has "proxies: http://proxy:3128 http://me:secret@proxy:3129 intern.example" "$out"; hasnt secret "$log"

test_that "quick commands need no proxy"
dry HTTP_PROXY=http://proxy:3128 KUBEDRYRUN_CA=/nowhere -- lint
is 0 "$code"; hasnt _PROXY "$log"

test_that "a build gets the proxy too"
dry IMAGE=missing HTTPS_PROXY=http://me:secret@proxy:3128 -- lint
has "[--build-arg] [https_proxy]" "$log"; hasnt secret "$log"

test_that "a proxy on this machine gets the name that it has in a container"
dry UNAME=Darwin HTTP_PROXY=http://me:secret@localhost:3128/ HTTPS_PROXY=127.0.0.1:3129 -- test
has "proxies: http://me:secret@host.docker.internal:3128/ host.docker.internal:3129" "$out"
dry SYSTEM=Desktop HTTPS_PROXY=http://localhost -- test
has "proxies:  http://host.docker.internal" "$out"
dry UNAME=Darwin HTTPS_PROXY=http://localhost.example:3128 -- test
has "proxies:  http://localhost.example:3128" "$out"

test_that "docker itself runs on this machine, so it still uses the address of the learner"
dry IMAGE=missing UNAME=Darwin https_proxy=http://localhost:3128 -- test
has "docker: http://localhost:3128 steps: http://host.docker.internal:3128" "$out"
has "proxies:  http://host.docker.internal:3128" "$out"

test_that "without such a name, one sentence says what to do"
dry HTTPS_PROXY=http://me:secret@localhost:3128 -- test
is 1 "$code"; has "another address of this machine" "$out"; hasnt secret "$out"; hasnt "[run]" "$log"
dry HTTPS_PROXY=http://localhost:3128 -- lint
is 0 "$code"

test_that "a certificate is mounted alone, and nobody can write to it"
printf '%s\n' '-----BEGIN CERTIFICATE-----' 'MII=' '-----END CERTIFICATE-----' > "$tmp/company.pem"
dry "KUBEDRYRUN_CA=$tmp/company.pem" -- test
has "[-v] [$tmp/company.pem:/certificates.pem:ro]" "$log"; has "[-e] [SSL_CERT_FILE=/certificates.pem]" "$log"
dry "KUBEDRYRUN_CA=${tmp#/}/company.pem" -- test
has "[-v] [//${tmp#/}/company.pem:/certificates.pem:ro]" "$log"

test_that "a build trusts the certificate, and the image is still the same"
dry IMAGE=missing "KUBEDRYRUN_CA=$tmp/company.pem" -- lint
has "[--secret] [id=certificates,src=$tmp/company.pem]" "$log"
has "RUN --mount=type=secret,id=certificates export SSL_CERT_FILE=/run/secrets/certificates; pip install" "$log"

test_that "what is not a certificate is refused"
printf '0\202\003\001' > "$tmp/company.der"
dry "KUBEDRYRUN_CA=$tmp/company.der" -- test
is 1 "$code"; has "openssl x509 -inform der" "$out"; hasnt "[run]" "$log"
for wrong in "$tmp" "$tmp/nowhere.pem"; do
  dry "KUBEDRYRUN_CA=$wrong" -- test
  is 1 "$code"; has "KUBEDRYRUN_CA must be a file" "$out"; hasnt "[run]" "$log"
done

if [ "$failed" -gt 0 ]; then echo "$failed problems"; exit 1; fi
echo "ok    ./dryrun"
