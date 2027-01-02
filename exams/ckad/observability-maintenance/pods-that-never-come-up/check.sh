corrected() { field rs/leather '{.spec.template.spec.containers[0].image}' nginx:1.29-alpine; } # lint: not in the question
both_run() {
  corrected
  field rs/leather '{.status.readyReplicas}' 2
}

check 1 "The reason was saved" grep -E 'ErrImagePull|ImagePullBackOff|(Failed to pull|Back-off pulling) image' /opt/course/tannery/reason.txt
check 1 "The typing mistake is corrected" corrected
check 2 "Both Pods are ready" both_run
