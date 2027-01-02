try_lantern() {
  kubectl create --dry-run=server -f - <<YAML
apiVersion: festival.example.com/v1
kind: Lantern
metadata:
  name: trial
  namespace: festival
spec: $1
YAML
}
kind_exists() {
  prints 'COLOR' kubectl get lt north
  prints '^north +red' kubectl get lanterns north --no-headers
  field lanterns.festival.example.com/north '{.spec.brightness}' 7
}
bad_ones_refused() {
  try_lantern '{color: blue, brightness: 1}'
  try_lantern '{color: blue}'
  must_fail try_lantern '{brightness: 5}'
  must_fail try_lantern '{color: blue, brightness: 11}'
  must_fail try_lantern '{color: blue, brightness: 0}'
  must_fail try_lantern '{color: blue, brightness: bright}'
}

check 3 "The Lantern north can be read back with its color" kind_exists
check 4 "The API server refuses Lanterns that break the rules" bad_ones_refused
