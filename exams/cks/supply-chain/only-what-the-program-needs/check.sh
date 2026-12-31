image=icehouse/prices:2.0
as_candidate() { runuser -u candidate -- env -C /home/candidate HOME=/home/candidate "$@"; }
is_there() { as_candidate podman image exists $image || { echo "There is no image $image"; return 1; }; }
only_the_page() {
  local more
  is_there
  # The page and the files of the build, wherever they are
  more=$(as_candidate podman run --rm --pull=never --network none --user 0 --entrypoint find $image \
    / -xdev -type f '(' -path '/www/*' -o -name page.pl -o -name prices.csv -o -name Dockerfile ')')
  [[ $more == /www/index.html ]] || { echo "Files in the image: ${more:-none}"; return 1; }
  (($(as_candidate podman image inspect --format '{{.Size}}' $image) < 10000000)) || { echo "The image is larger than 10 MB"; return 1; }
}
no_password() {
  is_there
  # All layers, and everything that the image says about itself. "grep -q" would stop reading when it finds something,
  # podman would fail because of that, and the "if" would take it for "not found"
  if as_candidate podman save --quiet --format docker-archive $image | grep -a polar-bear-7 > /dev/null; then
    echo "The password is still in the image"
    return 1
  fi
}
serves_the_page() {
  local id code=0
  id=$(as_candidate podman run -d --pull=never --network none $image)
  prints 'Bag of cubes: 2 pounds' as_candidate podman exec "$id" \
    sh -c 'for i in 1 2 3 4 5; do wget -qO- -T1 127.0.0.1:8080 && exit; sleep 0.5; done; echo "no answer on port 8080"; exit 1' || code=1
  prints '^1000$' as_candidate podman exec "$id" stat -c %u /proc/1 || code=1
  as_candidate podman rm -f -t 0 "$id" > /dev/null
  return $code
}

check 3 "The image contains the page, and nothing else of the build" only_the_page
check 2 "The password is nowhere in the image" no_password
check 2 "The image serves the page as the user 1000 on port 8080" serves_the_page
