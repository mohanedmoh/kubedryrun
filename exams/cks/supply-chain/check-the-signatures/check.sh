refused() {
  local file=/opt/course/courthouse/refused.txt
  [[ -s $file ]] || { echo "The file $file is missing or empty"; return 1; }
  # With or without a folder in front of the name
  tr -d ' \r' < $file | sed 's|.*/||' | grep -v '^$' | sort -u
}
three_refused() {
  [[ $(refused) == $'gavel-1.6.yaml\ngavel-1.7.yaml\ngavel-1.8.yaml' ]] || { refused; return 1; }
}
runs_the_signed_release() {
  ready deployment/gavel
  prints '^release 1\.5$' kubectl logs deployment/gavel
}

check 3 "The file names all manifests without a right signature" three_refused
check 2 "The newest signed release runs" runs_the_signed_release
