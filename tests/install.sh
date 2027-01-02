#!/bin/sh
# Tests install.sh with a fake curl, wget and docker, and releases that are made here.
# Needs no network:  sh tests/install.sh
set -u

here=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/install-test.XXXXXX")
tmp=$(CDPATH='' cd -- "$tmp" && pwd -P)
trap 'rm -rf "$tmp"' EXIT
failed=0

mkdir "$tmp/tools" "$tmp/curl" "$tmp/wget" "$tmp/docker" "$tmp/releases"
for tool in sh cat cp dirname grep gzip head mkdir mktemp mv pwd rm rmdir sed tar; do
  path=$(command -v "$tool") && [ -x "$path" ] && ln -s "$path" "$tmp/tools/$tool"
done

# release <version> <question>: an archive like the one that GitHub makes of a tag
release() {
  source="$tmp/source/kubedryrun-${1#v}"
  mkdir -p "$source/exams/tea/brewing/$2"
  printf '#!/bin/sh\necho %s\n' "$1" > "$source/dryrun"
  chmod +x "$source/dryrun"
  echo "version of $1" > "$source/versions.env"
  echo "$2" > "$source/exams/tea/brewing/$2/question.md"
  echo "only in $1" > "$source/only-$1"
  tar -czf "$tmp/releases/$1.tar.gz" -C "$tmp/source" "kubedryrun-${1#v}"
  rm -r "$tmp/source"
}
release v1.0.0 green-tea
release v1.1.0 black-tea

cat > "$tmp/curl/curl" <<'FAKE'
#!/bin/sh
echo "curl $*" >> "$LOG"
for url; do :; done
file='' format=''
while [ $# -gt 1 ]; do
  case $1 in -o) file=$2; shift ;; -w) format=$2; shift ;; esac
  shift
done
[ -z "${OFFLINE:-}" ] || exit 6
case $url in
  */releases/latest)
    [ "$format" = '%{url_effective}' ] && printf '%s' "${url%/latest}/tag/${LATEST:-v1.1.0}" ;;
  */archive/refs/tags/*)
    [ -f "$RELEASES/${url##*/}" ] || exit 22
    case ${DOWNLOAD:-} in
      stops) head -c 100 "$RELEASES/${url##*/}" > "$file"; exit 18 ;;
      short) head -c 100 "$RELEASES/${url##*/}" > "$file" ;;
      *) cp "$RELEASES/${url##*/}" "$file" ;;
    esac ;;
esac
FAKE

cat > "$tmp/wget/wget" <<'FAKE'
#!/bin/sh
echo "wget $*" >> "$LOG"
for url; do :; done
case $url in
  */releases/latest)
    printf '  HTTP/1.1 302 Found\n  Location: %s\n' "${url%/latest}/tag/v1.1.0" >&2 ;;
  */archive/refs/tags/*)
    while [ $# -gt 1 ]; do [ "$1" != -O ] || file=$2; shift; done
    cp "$RELEASES/${url##*/}" "$file" ;;
esac
FAKE

cat > "$tmp/docker/docker" <<'FAKE'
#!/bin/sh
echo "docker $*" >> "$LOG"
[ -z "${RUNNING:-}" ] || echo 0123456789ab
FAKE
chmod +x "$tmp/curl/curl" "$tmp/wget/wget" "$tmp/docker/docker"

# get <settings> -- <arguments>: runs the installer in $work and sets $out, $code and $log
get() {
  LOG="$tmp/log"; : > "$LOG"
  path="$tmp/curl:$tmp/docker:$tmp/tools"
  settings="LOG=$LOG RELEASES=$tmp/releases"
  while [ "$1" != -- ]; do
    case $1 in PATH=*) path=${1#PATH=} ;; *) settings="$settings $1" ;; esac
    shift
  done
  shift
  # shellcheck disable=SC2086
  out=$(cd "$work" && env -i PATH="$path" $settings sh "$here/install.sh" "$@" 2>&1 </dev/null); code=$?
  log=$(cat "$LOG")
}
test_that() { name=$1; work=$(mktemp -d "$tmp/work.XXXXXX"); }
problem() { failed=$((failed + 1)); printf 'FAIL  %s: %s\n' "$name" "$1"; }
has()  { case "$2" in *"$1"*) ;; *) problem "expected '$1' in: $2" ;; esac; }
hasnt() { case "$2" in *"$1"*) problem "did not expect '$1' in: $2" ;; esac; }
is()   { [ "$1" = "$2" ] || problem "expected '$1', got '$2'"; }
there() { [ -e "$1" ] || problem "missing: ${1#"$work"/}"; }
gone() { [ ! -e "$1" ] || problem "should not be there: ${1#"$work"/}"; }
# Everything in $work, also hidden folders that a download left behind
listing() { (cd "$work" && find . | sort); }

test_that "the latest release is put into ./kubedryrun, and the next command is printed"
get --
is 0 "$code"; has "cd kubedryrun && ./dryrun exam ckad" "$out"
has "/releases/latest" "$log"; has "/archive/refs/tags/v1.1.0.tar.gz" "$log"; hasnt "api.github.com" "$log"
there "$work/kubedryrun/exams/tea/brewing/black-tea/question.md"
is v1.1.0 "$("$work/kubedryrun/dryrun")"
is "./kubedryrun" "$(cd "$work" && find . -maxdepth 1 -name '*kubedryrun*')"

test_that "another folder can be named, also with a space, and also one further down"
get -- "some where/my kubedryrun/"
is 0 "$code"; there "$work/some where/my kubedryrun/dryrun"; has "cd 'some where/my kubedryrun' && ./dryrun exam ckad" "$out"

test_that "a version can be given, with or without the v"
for wanted in v1.0.0 1.0.0; do
  rm -rf "$work/kubedryrun"
  get -- --version "$wanted"
  is 0 "$code"; hasnt "/releases/latest" "$log"; is v1.0.0 "$("$work/kubedryrun/dryrun")"
done

test_that "wrong arguments give one clear sentence and change nothing"
for arguments in "--version" "--verison v1.0.0" "one two" "--version v1/../2" "." "kubedryrun/.."; do
  # shellcheck disable=SC2086
  get -- $arguments
  is 1 "$code"; is 1 "$(printf '%s\n' "$out" | grep -c .)"; hasnt "curl" "$log"; is "." "$(listing)"
done

test_that "a version that does not exist is reported"
get -- --version v9.9.9
is 1 "$code"; has "v9.9.9" "$out"; has "/releases" "$out"; is "." "$(listing)"

test_that "without a network nothing is left behind"
get OFFLINE=yes --
is 1 "$code"; has "latest release" "$out"; is "." "$(listing)"

test_that "an update keeps the results, and drops what the new version no longer has"
get -- --version v1.0.0
mkdir -p "$work/kubedryrun/.kubedryrun/exam" "$work/kubedryrun/exams/tea/brewing/my-own-tea"
echo solved > "$work/kubedryrun/.kubedryrun/results.jsonl"
echo unfinished > "$work/kubedryrun/.kubedryrun/exam/state.json"
echo mine > "$work/kubedryrun/exams/tea/brewing/my-own-tea/question.md"
get --
is 0 "$code"; is v1.1.0 "$("$work/kubedryrun/dryrun")"
is solved "$(cat "$work/kubedryrun/.kubedryrun/results.jsonl")"
is unfinished "$(cat "$work/kubedryrun/.kubedryrun/exam/state.json")"
gone "$work/kubedryrun/only-v1.0.0"; gone "$work/kubedryrun/exams/tea/brewing/green-tea"
gone "$work/kubedryrun/exams/tea/brewing/my-own-tea"
is mine "$(cat "$work/kubedryrun.old-v1.0.0/exams/tea/brewing/my-own-tea/question.md")"
has "kubedryrun.old-v1.0.0" "$out"; has "exams/tea/brewing/my-own-tea" "$out"; hasnt "black-tea" "$out"
is "2" "$(cd "$work" && find . -maxdepth 1 -name '*kubedryrun*' | grep -c .)"

test_that "an update never replaces a folder that an earlier one kept"
mkdir "$work/kubedryrun.old-v1.0.0"
echo precious > "$work/kubedryrun.old-v1.0.0/file"
get -- --version v1.0.0
get --
is 0 "$code"; is "file" "$(ls "$work/kubedryrun.old-v1.0.0")"
is v1.0.0 "$("$work/kubedryrun.old-v1.0.0-2/dryrun")"; has "kubedryrun.old-v1.0.0-2" "$out"

test_that "the same version again changes nothing"
get --
before=$(listing)
get --
is 0 "$code"; has "already" "$out"; has "./dryrun exam ckad" "$out"; hasnt "/archive/" "$log"; is "$before" "$(listing)"

test_that "a git clone is left alone"
mkdir -p "$work/kubedryrun/.git"
before=$(listing)
get --
is 1 "$code"; has "git clone" "$out"; has "git pull" "$out"; hasnt "/archive/" "$log"; is "$before" "$(listing)"

test_that "anything else is left alone, also an empty folder, a file and a link"
mkdir "$work/empty" "$work/full"; echo mine > "$work/full/notes"; echo mine > "$work/file"
get -- --version v1.0.0 real
ln -s real "$work/link"
before=$(listing)
for folder in empty full file link; do
  get -- "$folder"
  is 1 "$code"; has "$folder" "$out"; hasnt "/archive/" "$log"
done
is "$before" "$(listing)"

test_that "without a folder name it does not install inside an installed one"
get --
work="$work/kubedryrun"; before=$(listing)
get --
is 1 "$code"; has "cd .." "$out"; is "$before" "$(listing)"

test_that "a download that fails leaves the old version working"
get -- --version v1.0.0
echo solved > "$work/kubedryrun/only-result"
before=$(listing)
for how in stops short; do
  get "DOWNLOAD=$how" --
  is 1 "$code"; has "Nothing was changed" "$out"; is "$before" "$(listing)"
done
is v1.0.0 "$("$work/kubedryrun/dryrun")"

test_that "nothing is updated while kubedryrun is running"
get -- --version v1.0.0
before=$(listing)
get RUNNING=yes --
is 1 "$code"; has "running" "$out"; has "name=^kubedryrun-engine\$" "$log"; hasnt "/archive/" "$log"; is "$before" "$(listing)"

test_that "without Docker it installs, and says that Docker is needed"
get "PATH=$tmp/curl:$tmp/tools" --
is 0 "$code"; has "needs Docker" "$out"; there "$work/kubedryrun/dryrun"

test_that "wget works where there is no curl"
get "PATH=$tmp/wget:$tmp/docker:$tmp/tools" --
is 0 "$code"; has "wget" "$log"; is v1.1.0 "$("$work/kubedryrun/dryrun")"

test_that "without curl and wget it says what is missing"
get "PATH=$tmp/docker:$tmp/tools" --
is 1 "$code"; has "curl or wget" "$out"; is "." "$(listing)"

test_that "a script that arrives only in part does nothing"
size=$(wc -c < "$here/install.sh")
for part in $((size / 4)) $((size / 2)) $((size - 40)); do
  : > "$tmp/log"
  (cd "$work" && head -c "$part" "$here/install.sh" | env -i PATH="$tmp/curl:$tmp/tools" LOG="$tmp/log" sh) >/dev/null 2>&1
  is "" "$(cat "$tmp/log")"; is "." "$(listing)"
done

if [ "$failed" -gt 0 ]; then echo "$failed problems"; exit 1; fi
echo "ok    install.sh"
