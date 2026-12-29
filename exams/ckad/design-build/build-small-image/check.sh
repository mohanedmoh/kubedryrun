as_candidate() { runuser -u candidate -- env -C /home/candidate HOME=/home/candidate "$@"; }
# The page, asked for inside the container, and the user of its first process
from_inside() {
  as_candidate podman run --rm --pull=never --network none brewery/shop:1.0 sh -c "$1"
}
runs_as_1000() {
  prints '^1000$' from_inside 'id -u'
}
serves_the_page() {
  local id code=0
  id=$(as_candidate podman run -d --pull=never --network none brewery/shop:1.0)
  prints 'Fresh beer' as_candidate podman exec "$id" \
    sh -c 'for i in 1 2 3 4 5; do wget -qO- -T1 127.0.0.1:8080 && exit; sleep 0.5; done; echo "no answer on port 8080"; exit 1' || code=1
  as_candidate podman rm -f -t 0 "$id" >/dev/null
  return $code
}
saved_as_oci() {
  local id
  prints 'brewery/shop:1.0' tar -xOf /opt/course/brewery/shop.tar index.json
  # The file holds the image as it is now, and not an older one
  id=$(as_candidate podman image inspect --format '{{.Id}}' brewery/shop:1.0)
  prints "blobs/sha256/$id" tar -tf /opt/course/brewery/shop.tar
}

check 2 "The container runs as the user 1000" runs_as_1000
check 3 "The web server listens on port 8080" serves_the_page
check 2 "The image was saved as an OCI archive" saved_as_oci
