class_is_right() {
  field storageclass/pottery-keep '{.provisioner}' rancher.io/local-path # lint: not in the question
  field storageclass/pottery-keep '{.reclaimPolicy}' Retain # lint: not in the question
  field storageclass/pottery-keep '{.volumeBindingMode}' WaitForFirstConsumer # lint: not in the question
}
kiln_has_its_volume() {
  local volume
  field pvc/glazes '{.spec.storageClassName}' pottery-keep
  field pvc/glazes '{.spec.resources.requests.storage}' 50Mi
  field pvc/glazes '{.spec.accessModes[*]}' ReadWriteOnce
  ready deployment/kiln
  volume=$(kubectl get pvc glazes -o jsonpath='{.spec.volumeName}')
  field "pv/$volume" '{.spec.persistentVolumeReclaimPolicy}' Retain # lint: not in the question
}

check 3 "The class pottery-keep keeps volumes and waits for a Pod" class_is_right
check 3 "The Pod of kiln runs with a volume of this class" kiln_has_its_volume
