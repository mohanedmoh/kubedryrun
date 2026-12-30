permitted=registry.k8s.io/pause:3.10
# "dry-run=server" asks the API server, but creates nothing
pod() { # <namespace> <image> [image of an init container]
  jq -n --arg good $permitted --arg image "$2" --arg first "${3:-}" '{apiVersion: "v1", kind: "Pod", metadata: {name: "probe"}, spec: (
    {containers: [{name: "good", image: $good}, {name: "probe", image: $image}]} +
    if $first == "" then {} else {initContainers: [{name: "first", image: $first}]} end)}' |
    kubectl --namespace "$1" create --dry-run=server -f - 2>&1
}
refused() {
  local answer
  if answer=$(pod "$@"); then
    echo "The API server accepts a Pod with the images ${*:2}"
    return 1
  fi
  grep -q shipyard-registry <<< "$answer" || { echo "$answer"; return 1; }
}
refuses_other_registries() {
  refused shipyard busybox:1.37
  refused shipyard registry.k8s.io.example.com/pause:3.10
}
refuses_init_containers() {
  refused shipyard $permitted docker.io/library/busybox:1.37
}
accepts_the_rest() {
  refuses_other_registries
  pod shipyard $permitted
  pod shipyard $permitted $permitted
  pod default busybox:1.37
}

check 2 "Pods with an image from somewhere else are refused" refuses_other_registries
check 2 "This counts for init containers too" refuses_init_containers
check 2 "Pods with permitted images and Pods in other namespaces are accepted" accepts_the_rest
