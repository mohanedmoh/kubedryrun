# The alerts of one night. The first number is the second in which something happened
jq -nc '
  def alert($second; $priority; $rule; $namespace; $pod; $command): (1798495200 + $second) as $time | {
    hostname: "node-1", priority: $priority, rule: $rule, source: "syscall",
    time: ($time | strftime("%Y-%m-%dT%H:%M:%S.000000000Z")),
    output: "\($time | strftime("%H:%M:%S")).000000000: \($priority) \($rule) | command=\($command) k8s_pod_name=\($pod) k8s_ns_name=\($namespace)",
    output_fields: {"k8s.ns.name": $namespace, "k8s.pod.name": $pod, "proc.cmdline": $command, "user.name": "root"}};
  "Terminal shell in container" as $shell |
  "Drop and execute new binary in container" as $program |
  [
    (range(80) | alert(. * 270 + 14; "Notice"; "Contact K8S API Server From Container"; "kitchen"; "menu-6d5f7c9b8-\(["k2x9p", "w7m4z"][. % 2])"; "menu --watch")),
    (range(40) | alert(. * 540 + 90; "Warning"; "Read sensitive file untrusted"; "casino"; "roulette-7f9c6d8b5-qz4tn"; "backup --file /etc/shadow")),
    (range(30) | alert(. * 700 + 33; "Notice"; "Run shell untrusted"; "bar"; "drinks-59d8f7c6b4-m8vkc"; "sh -c ./refill")),
    alert(2210; "Notice"; $shell; "casino"; "roulette-7f9c6d8b5-qz4tn"; "sh"),
    alert(3127; "Critical"; $program; "casino"; "slots-84c7b9f6d-h5j2w"; "./slots --update"),
    alert(9301; "Notice"; $shell; "casino"; "blackjack-6b8d9c7f5-t9r3x"; "sh"),
    alert(9422; "Warning"; "Read sensitive file untrusted"; "casino"; "blackjack-6b8d9c7f5-t9r3x"; "cat /etc/shadow"),
    alert(10875; "Critical"; $program; "casino"; "blackjack-6b8d9c7f5-t9r3x"; "/tmp/dealer --to 203.0.113.99:4444"),
    alert(14020; "Notice"; $shell; "bar"; "drinks-59d8f7c6b4-m8vkc"; "sh"),
    alert(14512; "Critical"; $program; "bar"; "drinks-59d8f7c6b4-m8vkc"; "/tmp/mixer --to 198.51.100.4:8080")
  ] | sort_by(.time)[]' > /opt/course/casino/falco.json
