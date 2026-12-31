runtime_is_right() {
  local runtime
  runtime=$(kubectl get node -o jsonpath='{.items[0].status.nodeInfo.containerRuntimeVersion}')
  prints "${runtime%%:*}.*${runtime##*/}" cat /opt/course/observatory/runtime.txt
}
# crictl shows the first 13 characters of an ID, which is enough
container_is_right() {
  local ids found
  # The second one is from before a restart of the machine
  ids=$(kubectl get pod telescope -o jsonpath='{.status.containerStatuses[0].containerID} {.status.containerStatuses[0].lastState.terminated.containerID}')
  found=$(tr -d '[:space:]' < /opt/course/observatory/container.txt)
  found=${found##*/}
  [[ ${#found} -ge 12 && $ids == *"/$found"* ]] || { echo "'$found' is not the ID of the container"; return 1; }
}

check 2 "The configuration of the network plugin" prints '^/etc/cni/net\.d/10-kindnet\.conflist$' cat /opt/course/observatory/network.txt
check 2 "The name and the version of the container runtime" runtime_is_right
check 3 "The ID of the container" container_is_right
