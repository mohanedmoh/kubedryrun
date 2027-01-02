#!/bin/sh
# Records docs/demo/demo.gif: somebody chooses an exam on the start page, solves one task, and reads the report.
# Needs ffmpeg, and a terminal. It uses a copy of the repo, so your own results are safe.
set -eu

[ -t 0 ] && [ -t 1 ] || { echo "Run this in a terminal." >&2; exit 1; }
repo=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
"$repo/dryrun" down # the demo shows how clusters are made. This stops here if you have an unfinished exam
engine=kubedryrun-engine
image=kubedryrun-browser-test
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/repo" "$work/frames"
docker build -q -t $image "$repo/engine/tests/browser" >/dev/null
(cd "$repo" && git ls-files -co --exclude-standard -z | xargs -0 tar -c) | tar -x -C "$work/repo"

# The start page picks tasks by chance. In the copy it always takes this seed, which begins with a task that is short
# and ends with something to see.
code=engine/kubedryrun/session.py
sed 's/random.randrange(1_000_000) if seed is None/62 if seed is None/' "$repo/$code" >"$work/repo/$code"
! cmp -s "$repo/$code" "$work/repo/$code" || { echo "$code has changed, so there is no seed for the demo" >&2; exit 1; }

solve() {
  until [ -e "$work/frames/started" ]; do
    docker inspect $engine >/dev/null 2>&1 || return 1
    sleep 1
  done
  docker exec -i $engine python - <"$repo/docs/demo/solve.py" && touch "$work/frames/solved"
}

film() {
  until docker logs $engine 2>/dev/null | grep -q 'key='; do sleep 1; done
  docker logs $engine >"$work/frames/start.txt" 2>&1
  solve 2>"$work/solve.log" &
  docker run --rm --init --network container:$engine --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$repo/docs/demo:/demo:ro" -v "$work/frames:/frames" $image python3 /demo/record.py >"$work/film.log" 2>&1 || true
  docker stop $engine >/dev/null
}

film &
film=$!
"$work/repo/dryrun" open || { kill $film; exit 1; }
wait $film
cat "$work/solve.log" "$work/film.log"
[ -e "$work/frames/done" ]
cat "$work/frames/command.list" "$work/frames/page.list" >"$work/frames/all.list"
ffmpeg -v error -y -f concat -i "$work/frames/all.list" -fps_mode vfr -filter_complex \
  '[0]split[a][b]; [a]palettegen[colours]; [b][colours]paletteuse=dither=none:diff_mode=rectangle' "$repo/docs/demo/demo.gif"
ls -lh "$repo/docs/demo/demo.gif"
