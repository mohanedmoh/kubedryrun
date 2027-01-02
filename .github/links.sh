#!/usr/bin/env bash
# Opens every link to another site in the documentation and in the questions. Needs bash and curl:  .github/links.sh
set -u
cd "$(dirname "$0")/.." || exit 1

broken=0
while read -r link; do
  status=$(curl -sSL --retry 3 --retry-max-time 120 --max-time 30 -o /dev/null -w '%{http_code}' "$link")
  case $?:$status in
    0:2*) ;;
    # Some sites refuse every program that is not a browser, or too many requests from the shared addresses of
    # GitHub. The page is there for a person, and failing for it every week would hide the links that are gone.
    0:403 | 0:429) echo "::warning::$link refuses this check ($status)" ;;
    *) echo "::error::$link does not open ($status)"; broken=1 ;;
  esac
done < <(grep -ohE "https://[^][ ()<>\"'\`|]+" ./*.md docs/*.md exams/*/*/*/meta.yaml | sed 's/[.,:;]*$//' | sort -u)
exit "$broken"
