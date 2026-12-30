default_values() {
  prints '^replicas: 1$' cat /opt/course/campsite/values.yaml
  prints '^season: spring$' cat /opt/course/campsite/values.yaml
  prints '^welcome: Bring your own tent$' cat /opt/course/campsite/values.yaml
}
installed() {
  helm -n campsite status summer
  ready deployment/summer
  field deployment/summer '{.status.readyReplicas}' 2
  prints '^summer 2027: Bring your own tent$' kubectl exec deployment/summer -- wget -qO- http://127.0.0.1
}
removed() {
  must_fail helm -n campsite status winter
  must_fail kubectl get deployment winter
}

check 1 "The default values were saved" default_values
check 3 "The release summer runs with its own values" installed
check 2 "The release that got stuck is gone" removed
