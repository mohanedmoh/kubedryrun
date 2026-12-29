# Every check must fail before the solution and pass after it. Test what happens, not how it was written.
new_image_answers() {
  ready deployment/web
  prints '1\.29' kubectl exec deployment/web -- nginx -v
}

check 3 "The web server runs in the new version" new_image_answers
check 2 "Two replicas are ready" field deployment/web '{.status.readyReplicas}' 2
