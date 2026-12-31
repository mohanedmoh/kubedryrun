answer() {
  local file=/opt/course/strongroom/answer.txt
  [[ -s $file ]] || { echo "The file $file is missing or empty"; return 1; }
  tr -d ' "\r' < $file | grep -v '^$' | sort
}
found_out() {
  [[ $(answer) == $'ip=203.0.113.50\nuser=olga' ]] || { answer; return 1; }
}
the_others_keep_their_rights() {
  local user
  must_fail kubectl auth can-i list secrets --as=olga
  for user in mia tom system:serviceaccount:strongroom:alarm; do
    kubectl auth can-i list secrets --as=$user || { echo "$user cannot read Secrets any more"; return 1; }
  done
}

check 3 "The file names the user and the address" found_out
check 2 "This user cannot read Secrets any more" must_fail kubectl auth can-i list secrets --as=olga
check 1 "All others keep their rights" the_others_keep_their_rights
