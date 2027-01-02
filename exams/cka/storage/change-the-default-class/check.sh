only_default() {
  field storageclass/dyehouse-fast '{.provisioner}' rancher.io/local-path
  field storageclass/dyehouse-fast '{.volumeBindingMode}' WaitForFirstConsumer
  kubectl get storageclass standard -o name
  prints '^dyehouse-fast$' bash -c "kubectl get storageclass -o json | jq -r '.items[] | select(.metadata.annotations[\"storageclass.kubernetes.io/is-default-class\"] == \"true\") | .metadata.name'"
  prints '^1$' bash -c "kubectl get storageclass -o json | jq '[.items[] | select(.metadata.annotations[\"storageclass.kubernetes.io/is-default-class\"] == \"true\")] | length'"
}
claim_gets_it() {
  field pvc/linen '{.spec.storageClassName}' dyehouse-fast
  field pvc/linen '{.spec.resources.requests.storage}' 50Mi
  field pvc/linen '{.spec.accessModes[*]}' ReadWriteOnce
}

check 4 "dyehouse-fast is the only default class" only_default
check 2 "The claim linen got the new class" claim_gets_it
