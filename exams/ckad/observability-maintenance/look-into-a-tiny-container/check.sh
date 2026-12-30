# Root on the node can read the volume of every Pod. A new Pod has a new number, and one with a shell gives it away
number_is_right() {
  local pod number
  field pod/tickets '{.spec.containers[*].image}' registry.k8s.io/pause:3.10
  pod=$(kubectl get pod tickets -o jsonpath='{.metadata.uid}')
  number=$(cat "/var/lib/kubelet/pods/$pod/volumes/kubernetes.io~empty-dir/data/ticket")
  [[ $(tr -d '[:space:]' < /opt/course/funfair/ticket.txt) == "$number" ]] || { echo "this is not the number in the container"; return 1; }
}
pod_is_the_same() {
  number_is_right
  ready pod/tickets
  field pod/tickets '{.status.containerStatuses[0].restartCount}' 0
}

check 4 "The file has the number of the last ticket" number_is_right
check 1 "The Pod runs as before" pod_is_the_same
