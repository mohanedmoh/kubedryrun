# The digest under which the host got the image with this tag
digest() { crictl inspecti -o json "$1" | jq -er '.status.repoDigests[0]' | cut -d @ -f 2; }
pinned() { # <kind of container> <name> <tag that it had>
  local image wanted
  image=$(kubectl get deployment seal -o json | jq -r --arg kind "$1" --arg name "$2" '.spec.template.spec[$kind][] | select(.name == $name).image')
  wanted=$(digest "$3")
  [[ $image == *"@$wanted" ]] || { echo "The container $2 has the image $image"; return 1; }
}
containers() {
  pinned containers web nginx:1.29-alpine
  pinned containers stamp busybox:1.37
}
all_of_them_run() {
  containers
  pinned initContainers warm-up busybox:1.37
  ready deployment/seal
}

check 2 "Both containers name their image by its digest" containers
check 1 "So does the init container" pinned initContainers warm-up busybox:1.37
check 2 "The Pod is ready with these images" all_of_them_run
