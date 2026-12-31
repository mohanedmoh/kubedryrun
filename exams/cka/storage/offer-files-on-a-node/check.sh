barrels_stay() {
  local volume
  volume=$(kubectl get pvc barrels -o jsonpath='{.spec.volumeName}')
  field "pv/$volume" '{.spec.persistentVolumeReclaimPolicy}' Retain # lint: not in the question
  prints 'twelve barrels of oak' kubectl exec deployment/cellar -- cat /barrels/list.txt
}
volume_is_right() {
  field pv/vineyard-labels '{.spec.hostPath.path}' /opt/course/vineyard/labels
  field pv/vineyard-labels '{.spec.capacity.storage}' 100Mi
  field pv/vineyard-labels '{.spec.accessModes[*]}' ReadWriteOnce
  field pv/vineyard-labels '{.spec.storageClassName}' vineyard
}
press_reads_the_files() {
  field pvc/labels '{.spec.volumeName}' vineyard-labels
  ready deployment/press
  prints 'Riesling 2026' kubectl exec deployment/press -- cat /labels/list.txt
}

check 2 "The volume of barrels stays when the claim is deleted, and has its data" barrels_stay
check 2 "The volume vineyard-labels is right" volume_is_right
check 3 "The Pod of press reads the files through its claim" press_reads_the_files
