claim_has_the_volume() {
  field pvc/grain '{.spec.volumeName}' windmill-grain
  field pvc/grain '{.status.phase}' Bound # lint: not in the question
  # The volume is still the one from the start
  field pv/windmill-grain '{.spec.capacity.storage}' 100Mi # lint: not in the question
  field pv/windmill-grain '{.spec.accessModes[*]}' ReadWriteOnce # lint: not in the question
  field pv/windmill-grain '{.spec.storageClassName}' windmill
}
mill_finds_the_file() {
  ready deployment/mill
  prints '40 sacks of rye' kubectl exec deployment/mill -- cat /grain/list.txt
}

check 3 "The claim grain has the unchanged volume windmill-grain" claim_has_the_volume
check 3 "The Pod of mill finds the file" mill_finds_the_file
