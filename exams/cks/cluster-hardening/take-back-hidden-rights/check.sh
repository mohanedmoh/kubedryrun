clerk() { kubectl auth can-i --as=system:serviceaccount:guildhall:clerk "$@"; }
treasurer() { kubectl auth can-i --as=system:serviceaccount:guildhall:treasurer "$@"; }
only_looks_at_pods() {
  clerk get pods
  clerk list pods
  clerk watch pods
  clerk get pods --subresource=log
  must_fail clerk create pods
  must_fail clerk delete pods
  must_fail clerk create pods --subresource=exec
}
reads_no_secrets() {
  must_fail clerk get secrets
  must_fail clerk list secrets
  must_fail clerk list secrets -n kube-system
  treasurer get secrets
  treasurer list secrets -n kube-system
}
changes_nothing() {
  must_fail clerk update configmaps
  must_fail clerk create deployments
  must_fail clerk delete services
  treasurer update configmaps
  treasurer create deployments
  treasurer create pods --subresource=exec
}

check 3 "The clerk looks at Pods and their logs, but cannot create them or start commands in them" only_looks_at_pods
check 3 "The clerk reads no Secrets anywhere, and the treasurer still does" reads_no_secrets
check 2 "The clerk changes nothing in the namespace, and the treasurer still can" changes_nothing
