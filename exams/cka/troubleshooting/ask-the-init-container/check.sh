coach_leaves() {
  ready deployment/coach
  prints '^4 horses are ready$' kubectl logs deployment/coach -c horses
  prints '^6 passengers have a seat$' kubectl logs deployment/coach -c passengers
  prints 'the coach leaves' kubectl logs deployment/coach -c coach
}

check 2 "The error message was saved" grep -F "error: /plan/horses does not say how many horses we need" /opt/course/stables/error.txt
check 3 "The Pod starts with all its containers" coach_leaves
