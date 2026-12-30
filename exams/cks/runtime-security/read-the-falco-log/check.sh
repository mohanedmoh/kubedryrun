answer() {
  local file=/opt/course/casino/answer.txt
  [[ -s $file ]] || { echo "The file $file is missing or empty"; return 1; }
  tr -d '"\r' < $file
}
found_out() {
  prints '^ *pod *= *blackjack-6b8d9c7f5-t9r3x *$' answer
  prints '^ *command *= *\/tmp\/dealer --to 203\.0\.113\.99:4444 *$' answer
}
# The guest asks by address, because the names stop working for a Pod in quarantine
page() { echo "http://$(kubectl get service "$1" -o jsonpath='{.spec.clusterIP}')"; }
in_quarantine() {
  ready deployment/blackjack
  must_fail kubectl exec guest -- wget -qO- -T 2 "$(page blackjack)"
  must_fail kubectl exec deployment/blackjack -- wget -qO- -T 2 "$(page roulette)"
}
the_others_still_play() {
  in_quarantine
  prints '^roulette$' kubectl exec guest -- wget -qO- -T 2 "$(page roulette)"
}

check 3 "The file names the Pod and the program" found_out
check 2 "The Pods of this Deployment are cut off in both directions" in_quarantine
check 1 "The other Pods can still talk to each other" the_others_still_play
