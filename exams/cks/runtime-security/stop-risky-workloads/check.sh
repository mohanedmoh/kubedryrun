stopped() { # <deployment> <jq expression about its Pods that is still true>
  field "deployment/$1" '{.spec.replicas}' 0
  kubectl get deployment "$1" -o json | jq -e ".spec.template.spec | $2" > /dev/null ||
    { echo "The Pods of the Deployment $1 have other settings now"; return 1; }
}
no_privileged_container() {
  stopped crane '.containers[1].securityContext.privileged'
  stopped winch '.initContainers[0].securityContext.privileged'
}
the_others_run() {
  no_privileged_container
  field deployment/bell '{.spec.replicas}' 0
  field deployment/depot '{.spec.replicas}' 0
  ready deployment/anchor
  ready deployment/buoy
  ready deployment/sail
  [[ $(kubectl get deployment anchor buoy sail -o jsonpath='{.items[*].status.readyReplicas}') == "1 1 1" ]] ||
    { echo "Not all of anchor, buoy and sail have a ready Pod"; return 1; }
}

check 2 "The Deployments with a privileged container are stopped" no_privileged_container
check 1 "The Deployment with a directory of the host is stopped" stopped depot '.volumes[0].hostPath'
check 1 "The Deployment that sees the processes of the host is stopped" stopped bell .hostPID
check 1 "All others go on running" the_others_run
