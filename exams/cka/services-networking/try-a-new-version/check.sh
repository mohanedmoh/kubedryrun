# new_shops <number> [curl options...]: how many of so many requests get the new shop
new_shops() {
  local number=$1 pages
  shift
  pages=$(for _ in $(seq "$number"); do curl -s --max-time 2 "$@" http://skatepark.localhost; done)
  [[ $(grep -c shop <<< "$pages") == "$number" ]] || { echo "not every request gets a page"; return 1; }
  grep -c 'new shop' <<< "$pages" || true
}
testers_see_the_new_one() {
  prints '^10$' new_shops 10 --header 'x-tester: yes'
  field httproute/shop '{.spec.hostnames[*]}' skatepark.localhost
}
# 5 of 50 on average. By chance alone, it is more than 15 or none at all about once in 200 times
one_in_ten_sees_the_new_one() {
  local new
  new=$(new_shops 50)
  ((new >= 1 && new <= 15)) || { echo "$new of 50 visitors got the new shop, expected about 5"; return 1; }
}

check 3 "Every request of a tester gets the new shop" testers_see_the_new_one
check 3 "About one in ten of the others gets it" one_in_ten_sees_the_new_one
