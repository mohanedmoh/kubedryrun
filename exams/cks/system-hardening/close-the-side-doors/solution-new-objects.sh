kubectl -n fortress delete service well
kubectl -n fortress expose deployment well --port=8080
kubectl -n fortress get deployment kitchen -o yaml | yq 'del(.spec.template.spec.containers[0].ports)' | kubectl replace -f -
kubectl -n fortress rollout status deployment kitchen --timeout=60s
