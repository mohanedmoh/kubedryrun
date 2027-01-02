#!/bin/sh
# Records docs/demo/demo.gif: an exam starts, one task is solved in the browser, and the report comes.
# Needs ffmpeg, and a terminal to draw the progress in. It uses a copy of the repo, so your own results are safe.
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

film() {
  until docker logs $engine 2>/dev/null | grep -q 'key='; do sleep 1; done
  docker logs $engine >"$work/frames/start.txt" 2>&1
  (docker exec -i $engine python - <"$repo/docs/demo/solve.py" && touch "$work/frames/solved") 2>"$work/solve.log" &
  docker run --rm --init --network container:$engine --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$repo/docs/demo:/demo:ro" -v "$work/frames:/frames" $image python3 /demo/record.py >"$work/film.log" 2>&1 || true
  docker stop $engine >/dev/null
}

film &
film=$!
# This seed begins with a task that is short and ends with something to see
"$work/repo/dryrun" exam ckad --seed 62 || { kill $film; exit 1; }
wait $film
cat "$work/solve.log" "$work/film.log"
[ -e "$work/frames/done" ]
ffmpeg -v error -y -f concat -i "$work/frames/list.txt" -fps_mode vfr -filter_complex \
  '[0]split[a][b]; [a]palettegen[colours]; [b][colours]paletteuse=dither=none:diff_mode=rectangle' "$repo/docs/demo/demo.gif"
ls -lh "$repo/docs/demo/demo.gif"
