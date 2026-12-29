# With --prefix, kubectl writes [pod/name/container] before each line. That is fine too.
all_errors() {
  local pods pod
  pods=$(kubectl get pod -l app=station --field-selector status.phase=Running -o jsonpath='{.items[*].metadata.name}')
  for pod in $pods; do
    prints "ERROR $pod: the wind sensor is frozen" cat /opt/course/weather/errors.txt
  done
  must_fail grep -q INFO /opt/course/weather/errors.txt
}
before_the_crash() {
  prints 'fatal: the antenna is stuck at 47 degrees' cat /opt/course/weather/radar.txt
  must_fail grep -q 'the radar works' /opt/course/weather/radar.txt
}

check 3 "The file has the errors of all Pods, and nothing else" all_errors
check 2 "The log from before the crash was saved" before_the_crash
