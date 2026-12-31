now() { date -u +%FT%T.%NZ; }
# The first alert of the rule after this moment. An alert has the time of the shell, however late Falco writes it
alert_since() { # <time>
  ssh worker sudo cat /var/log/falco/events.json |
    jq -sc --arg since "$1" 'map(select(.rule == "Shell in the palace" and .time > $since))[0] // empty'
}
# Every shell of the checks prints a number of its own
shell_in() {
  mark=$1-$RANDOM$RANDOM
  kubectl exec -n "$1" "$2" -- sh -c "echo $mark"
}
# Sets "alert" to the alert after a new shell in the palace. On a busy machine, Falco needs a few seconds for it
raises_an_alert() {
  local since end=$((SECONDS + 4))
  since=$(now)
  shell_in palace throne
  until alert=$(alert_since "$since") && [ -n "$alert" ]; do
    ((SECONDS < end)) || { echo "No alert after a shell in the Pod throne"; return 1; }
  done
}
is_critical() {
  raises_an_alert
  prints '^Critical$' jq -r .priority <<< "$alert"
}
says_who_and_what() {
  raises_an_alert
  prints 'throne' jq -r .output <<< "$alert"
  prints "sh -c echo $mark" jq -r .output <<< "$alert"
}
# A shell in the palace follows: Falco writes its alert after all earlier ones, and here it has to be the first
raises_none() { # <who> <command...>
  local start
  start=$(now)
  "${@:2}"
  raises_an_alert
  [ "$(alert_since "$start")" = "$alert" ] || { echo "$1 raises the alert too"; return 1; }
}
only_shells_and_only_there() {
  raises_none "A shell in the namespace palace-yard" shell_in palace-yard stable
  raises_none "The program echo" kubectl exec throne -- echo hello
}
leaves_the_others_alone() {
  raises_an_alert
  # shellcheck disable=SC2016
  prints '^unchanged$' ssh worker 'tar -xzOf /var/lib/kubedryrun/falco/falco-*.tar.gz --wildcards "*/etc/falco/falco_rules.yaml" | cmp - /etc/falco/falco_rules.yaml && echo unchanged'
}

WITHIN=30 check 3 "A shell in the namespace palace raises an alert" raises_an_alert
check 1 "The alert is critical" is_critical
check 1 "It names the Pod and the command" says_who_and_what
check 2 "Other programs, and shells in other namespaces, do not raise it" only_shells_and_only_there
check 1 "The rules that come with Falco are unchanged" leaves_the_others_alone
