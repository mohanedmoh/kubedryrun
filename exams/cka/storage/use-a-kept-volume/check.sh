claim_has_the_volume() {
  field pvc/photos '{.spec.volumeName}' attic-disk
  field pvc/photos '{.status.phase}' Bound
}
album_finds_the_file() {
  ready deployment/album
  prints 'summer at the lake' kubectl exec deployment/album -- cat /photos/list.txt
}

check 3 "The claim photos has the volume attic-disk" claim_has_the_volume
check 3 "The Pod of album finds the old file" album_finds_the_file
