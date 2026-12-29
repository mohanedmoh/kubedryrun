claim_is_bound() {
  field pvc/notes-data '{.spec.resources.requests.storage}' 200Mi
  field pvc/notes-data '{.spec.accessModes[*]}' ReadWriteOnce
  field pvc/notes-data '{.status.phase}' Bound # lint: not in the question
}
# Looks at the volume itself, on the node: the running Pod must have written to it
data_is_on_the_volume() {
  local folder pod
  ready deployment/notes
  folder=$(kubectl get pv "$(kubectl get pvc notes-data -o jsonpath='{.spec.volumeName}')" -o jsonpath='{.spec.hostPath.path}')
  pod=$(kubectl get pod -l app=notes --field-selector status.phase=Running -o jsonpath='{.items[0].metadata.name}')
  prints "started by $pod" find "$folder" -name notes.txt -exec cat {} +
}

check 2 "The claim notes-data has a volume" claim_is_bound
check 4 "The application writes to that volume" data_is_on_the_volume
