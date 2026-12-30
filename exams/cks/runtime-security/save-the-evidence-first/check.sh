whole_list() {
  local file=/opt/course/workshop/processes.txt
  prints 'night-shift' cat $file  # lint: not in the question
  prints 'httpd' cat $file
}
the_others_run() {
  local name
  field deployment/lathe '{.spec.replicas}' 0
  for name in drill sander saw; do
    field deployment/$name '{.status.readyReplicas}' 1
  done
}

check 3 "The file has the processes of the right container" whole_list
check 2 "The Deployment with the second program is stopped" field deployment/lathe '{.spec.replicas}' 0
check 1 "The others go on running" the_others_run
