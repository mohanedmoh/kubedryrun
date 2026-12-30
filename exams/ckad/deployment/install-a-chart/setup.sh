helm -n campsite install winter /opt/course/campsite/tents --set season="winter 2026"
# Helm notes this state before it starts to install, and changes it at the end. This looks as if it never got there
release=secret/sh.helm.release.v1.winter.v1
record=$(kubectl get "$release" -o jsonpath='{.data.release}' | base64 -d | base64 -d | gunzip |
  jq -c '.info.status = "pending-install"' | gzip | base64 -w 0 | base64 -w 0)
kubectl patch "$release" --patch "{\"metadata\": {\"labels\": {\"status\": \"pending-install\"}}, \"data\": {\"release\": \"$record\"}}"
helm -n campsite status winter | grep pending-install
