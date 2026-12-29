# shellcheck shell=bash
# Helpers for check.sh. How to use them: docs/adding-a-scenario.md
#
# Every check prints one line:  @@check <tab> passed|failed <tab> points <tab> title <tab> reason
# Title and reason are base64, so any character survives.
#
# WAIT    seconds that all checks of a script may wait together until they are true; 0 tries each one once
# WITHIN  the same for one check:  WITHIN=60 check 2 "The job ran" ...
# LIMIT   seconds that one attempt may take

set -a # functions and variables of check.sh reach the new Bash in which each check runs

_deadline=$((SECONDS + ${WAIT:-10}))
_encode() { printf %s "$1" | base64 -w0; }

# check <points> "<title>" <command> [arguments...]
# A new Bash per check, because inside an "if" Bash would ignore failing lines.
check() {
  local points=$1 title=$2 output status reason end=$_deadline
  shift 2
  [[ -z ${WITHIN:-} || ${WAIT:-10} == 0 ]] || end=$((SECONDS + WITHIN))
  while :; do
    # shellcheck disable=SC2016 # the new Bash expands it
    output=$(timeout -k 1 "${LIMIT:-10}" bash -Eeuo pipefail -c \
      'trap '\''echo "::failed::$BASH_COMMAND"'\'' ERR; "$@"' check "$@" 2>&1 </dev/null)
    status=$?
    ((status == 0 || SECONDS >= end)) && break
    sleep 0.2
  done
  if ((status == 0)); then
    reason=
  elif ((status == 124 || status == 137)); then
    reason="took longer than ${LIMIT:-10} seconds"
  else
    reason=$(grep -v '^::failed::' <<<"$output" | tail -n 5)
    [[ -n $reason ]] || reason="this command failed: $(grep -m1 -oP '^::failed::\K.*' <<<"$output")"
    reason=${reason/#'this command failed: "$@"'/this command failed: $*}
  fi
  printf '\n@@check\t%s\t%s\t%s\t%s\n' "$( ((status)) && echo failed || echo passed)" \
    "$points" "$(_encode "$title")" "$(_encode "$reason")"
}

# field <resource> <jsonpath> <value>: the live value is exactly this one
field() {
  local found
  found=$(kubectl get "$1" -o jsonpath="$2")
  [[ $found == "$3" ]] || { echo "$1 $2: expected $3, found ${found:-nothing}"; return 1; }
}

# prints <pattern> <command> [arguments...]: the command works and its output matches
prints() {
  local pattern=$1 output
  shift
  output=$("$@" 2>&1) || { echo "$output"; return 1; }
  grep -qE -- "$pattern" <<<"$output" && return
  # The learner sees the last 5 lines of a check
  if (($(wc -l <<<"$output") > 4)); then
    printf '%s\n' "expected output like '$pattern', but it ended with:" "$(tail -n 4 <<<"$output")"
  else
    echo "expected output like '$pattern', got: $output"
  fi
  return 1
}

# ready <resource>: a Pod is ready, or the rollout of a Deployment, StatefulSet or DaemonSet is finished
ready() {
  case $1 in
    pod/* | pods/* | po/*)
      [[ $(kubectl get "$1" -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}') == True ]] ||
        { echo "$1 is not ready: $(kubectl get "$1" --no-headers)"; return 1; }
      ;;
    *) kubectl rollout status "$1" --timeout=1s ;;
  esac
}

# must_fail <command> [arguments...]: the command ran and failed.
# Bash ignores a plain "! command", and a broken cluster must not look like a blocked connection.
must_fail() {
  local output word in_pod=no
  if output=$("$@" 2>&1); then
    echo "should have failed but worked: $*"
    return 1
  fi
  [[ $1 == kubectl ]] || return 0
  for word in "$@"; do
    [[ $word != -- ]] || break
    [[ $word != exec ]] || in_pod=yes
  done
  if [[ $in_pod == yes ]]; then
    # 126 and 127 come from the shell in the Pod: the program is not there
    ! grep -E 'command terminated with exit code' <<<"$output" | grep -qvE 'code 12[67]$' || return 0
  else
    grep -qE 'connection to the server|Unable to connect|handshake|i/o timeout' <<<"$output" || return 0
  fi
  echo "could not be tested: $(tail -n 1 <<<"$output")"
  return 1
}
