cluster_answers() {
  kubectl get --raw=/readyz
  field configmap/timetable '{.data.first}' 05:12
}

check 2 "The line from the log" prints '127\.0\.0\.1:2397' cat /opt/course/tramway/error.txt
WITHIN=60 check 5 "The cluster answers and still has its data" cluster_answers
