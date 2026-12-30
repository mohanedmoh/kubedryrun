# "dry-run=server" asks the API server, but creates nothing
refuses_ordinary_pods() {
  field namespace/mint '{.metadata.labels.pod-security\.kubernetes\.io/enforce}' restricted
  must_fail kubectl run probe --image=busybox:1.37 --dry-run=server
}
accepts_the_new_pods() {
  refuses_ordinary_pods
  kubectl get deployment press -o json |
    jq '{apiVersion: "v1", kind: "Pod", metadata: {name: "probe"}, spec: .spec.template.spec}' |
    kubectl create --dry-run=server -f -
  ready deployment/press
}
status() { kubectl exec deployment/press -c web -- grep -E '^(Uid|CapBnd|NoNewPrivs|Seccomp):' /proc/1/status; }
runs_with_few_rights() {
  ready deployment/press
  prints '^Uid:\s1000\s' status
  prints '^CapBnd:\s0000000000000000$' status
  prints '^NoNewPrivs:\s1$' status
  prints '^Seccomp:\s2$' status
  prints '40 coins' curl -s --max-time 2 "http://$(kubectl get service press -o jsonpath='{.spec.clusterIP}'):8080"
}

check 2 "The namespace enforces the standard" refuses_ordinary_pods
check 3 "It accepts the new Pods of press" accepts_the_new_pods
check 2 "The Pod of press works with few rights" runs_with_few_rights
