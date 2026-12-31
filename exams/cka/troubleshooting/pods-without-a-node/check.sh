scheduler_works() {
  prints '^True$' kubectl -n kube-system get pod -l component=kube-scheduler -o jsonpath='{.items[*].status.conditions[?(@.type=="Ready")].status}'
}
horses_run() {
  ready deployment/horses
  field deployment/horses '{.spec.template.spec.nodeName}' ""
}

check 1 "The name of the component" prints '^(kube-)?scheduler' cat /opt/course/carousel/component.txt
WITHIN=60 check 4 "The scheduler works" scheduler_works
check 2 "The Pods of horses run" horses_run
