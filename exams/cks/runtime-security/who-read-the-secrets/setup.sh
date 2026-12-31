# The night from 28 to 29 December, from 20:00 on. The first number is the second in which something happened
jq -nc '
  def event($second; $user; $ip; $verb; $resource; $name; $code): {
    kind: "Event", apiVersion: "audit.k8s.io/v1", level: "Metadata", stage: "ResponseComplete",
    verb: $verb, user: {username: $user}, sourceIPs: [$ip],
    objectRef: ({resource: $resource, namespace: "strongroom"} + if $name == "" then {} else {name: $name} end),
    responseStatus: {code: $code},
    requestReceivedTimestamp: (1798488000 + $second | strftime("%Y-%m-%dT%H:%M:%SZ"))};
  [
    (range(120) | event(. * 300 + 11; "system:serviceaccount:strongroom:alarm"; "10.244.0.8"; "get"; "secrets"; "safe"; 200)),
    (range(90) | event(. * 400 + 52; "olga"; "10.4.0.33"; "list"; "pods"; ""; 200)),
    (range(70) | event(. * 510 + 95; "victor"; "10.4.0.35"; "list"; "pods"; ""; 200)),
    event(610; "mia"; "10.4.0.21"; "create"; "rolebindings"; "visitors"; 201),
    event(4215; "tom"; "10.4.0.40"; "get"; "secrets"; "safe"; 200),
    event(9120; "tom"; "198.51.100.7"; "get"; "secrets"; "menu"; 200),
    event(12333; "victor"; "192.0.2.61"; "get"; "secrets"; "safe"; 403),
    event(12391; "victor"; "192.0.2.61"; "list"; "secrets"; ""; 403),
    event(17702; "olga"; "203.0.113.50"; "get"; "secrets"; "safe"; 403),
    event(17740; "olga"; "203.0.113.50"; "list"; "rolebindings"; ""; 200),
    event(17809; "olga"; "203.0.113.50"; "create"; "rolebindings"; "system-health"; 201),
    event(17826; "olga"; "203.0.113.50"; "list"; "secrets"; ""; 200),
    event(21507; "mia"; "10.4.0.21"; "list"; "secrets"; ""; 200)
  ] | sort_by(.requestReceivedTimestamp)[]' > /opt/course/strongroom/audit.log
