#!/usr/bin/env bash
# Says which tools have a newer version than the one in this repo, which Dependabot cannot read.
# Needs bash, curl and git:  .github/versions.sh
set -u -o pipefail
cd "$(dirname "$0")/.." || exit 1

failed=0
summary=${GITHUB_STEP_SUMMARY:-/dev/null}

pinned() { sed -n "s/^$1=//p" versions.env; }

release() {
  url=$(curl -sSfLI --retry 3 --max-time 30 -o /dev/null -w '%{url_effective}' "https://github.com/$1/releases/latest") &&
    echo "${url##*/}"
}

# compare <name> <ours> <newest> <what to change>. A newer version is not a failure: a red run every week would hide
# a scenario that stopped working.
compare() {
  if [ -z "$3" ]; then
    echo "::error::The newest version of $1 could not be found"
    failed=1
  elif [ "$(printf '%s\n' "$2" "$3" | sort -V | tail -n 1)" != "$2" ]; then
    echo "::warning::$1 $3 is out, and this repo uses $2. $4"
    echo "- $1 $3 is out, and this repo uses $2. $4" >> "$summary"
  fi
}

download=https://github.com
kind=$(release kubernetes-sigs/kind)
compare kind "$(pinned KIND)" "$kind" \
  "Change KIND in versions.env. Checksums: $download/kubernetes-sigs/kind/releases/tag/$kind (files .sha256sum)"
helm=$(release helm/helm)
compare Helm "$(pinned HELM)" "$helm" \
  "Change HELM in versions.env. Checksums: https://get.helm.sh/helm-$helm-linux-amd64.tar.gz.sha256sum, and arm64"
yq=$(release mikefarah/yq)
compare yq "$(pinned YQ)" "$yq" \
  "Change YQ in versions.env. Checksums: $download/mikefarah/yq/releases/tag/$yq (the SHA-256 column of 'checksums')"
ttyd=$(release tsl0922/ttyd)
compare ttyd "$(pinned TTYD)" "$ttyd" \
  "Change TTYD in versions.env. Checksums: $download/tsl0922/ttyd/releases/download/$ttyd/SHA256SUMS"
compare ShellCheck "$(pinned SHELLCHECK)" "$(release koalaman/shellcheck)" "Change SHELLCHECK in versions.env."

# Only the major version of Docker and the minor version of Python and Kubernetes are pinned
docker=$(release moby/moby | sed -n 's/^docker-v\([0-9]*\)\..*/\1/p')
compare Docker "$(pinned DOCKER_CLI)" "$docker" "Change DOCKER_CLI in versions.env."
python=$(git ls-remote --tags --refs https://github.com/python/cpython 'v3.*' |
  sed -n 's|.*refs/tags/v\(3\.[0-9]*\)\.[0-9]*$|\1|p' | sort -V | tail -n 1)
compare Python "$(pinned PYTHON)" "$python" "Change PYTHON in versions.env."
kubernetes=$(curl -sSfL --retry 3 --max-time 30 https://dl.k8s.io/release/stable.txt | sed -n 's/^v\([0-9]*\.[0-9]*\)\..*/\1/p')
ours=$(sed -n 's|^node_image: kindest/node:v\([0-9]*\.[0-9]*\)\..*|\1|p' exams/*/exam.yaml | sort -V | head -n 1)
compare Kubernetes "$ours" "$kubernetes" \
  "Change node_image in exams/*/exam.yaml once the real exams use it. The images and digests: $download/kubernetes-sigs/kind/releases"

exit "$failed"
