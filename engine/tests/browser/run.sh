#!/bin/sh
# Takes a whole exam in a real browser. It uses the made-up exam, in a copy of the repo, so your own results are safe.
# The pictures of every page end up in .kubedryrun/pictures.
set -eu

repo=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
pictures=$repo/.kubedryrun/pictures
mkdir -p "$pictures" "$work/repo"
image=kubedryrun-browser-test
docker build -q -t $image "$repo/engine/tests/browser" >/dev/null

(cd "$repo" && git ls-files -co --exclude-standard -z | xargs -0 tar -c) | tar -x -C "$work/repo"
rm -r "$work/repo/exams"
cp -R "$repo/engine/tests/exams" "$work/repo/exams"

# Runs ./dryrun with these words, and the named part of the test in the browser
part() {
  name=$1
  shift
  "$work/repo/dryrun" "$@" </dev/null >"$work/$name.log" 2>&1 &
  dryrun=$!
  until address=$(grep -o 'http://localhost:[0-9]*/?key=.*' "$work/$name.log"); do
    kill -0 $dryrun 2>/dev/null || { cat "$work/$name.log"; exit 1; }
    sleep 1
  done
  code=0
  # The port on this machine only has to answer. The browser shares the network of the engine instead,
  # because Docker Desktop has no "--network host" that reaches this machine.
  curl -fsS -o /dev/null "$address" || code=1
  docker run --rm --init --network container:kubedryrun-engine --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$repo/engine/tests/browser:/test:ro" -v "$pictures:/pictures" $image \
    python3 /test/take.py "$name" "http://localhost:8000/${address##*/}" || code=$?
  curl -fsS -o /dev/null "$address" || code=1 # it must be the same port until the end
  docker stop kubedryrun-engine >/dev/null
  wait $dryrun || code=1
  [ -z "$(docker ps -aq --filter name=^kubedryrun-base\$)" ] || { echo "The terminal still runs"; code=1; }
  [ $code = 0 ] || { cat "$work/$name.log"; exit $code; }
}

part first exam --seed 7
part unfinished open
part second exam
part practice try boil-water --browser
grep -c '"mode": "exam"' "$work/repo/.kubedryrun/results.jsonl" | grep -qx 2
part start open
[ ! -e "$work/repo/.kubedryrun/results.jsonl" ] || { echo "The history is still there"; exit 1; }
echo "The browser test passed. Pictures: $pictures"
