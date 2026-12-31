finds_the_deployment() {
  field hpa/treadmills '{.spec.scaleTargetRef.kind} {.spec.scaleTargetRef.name}' "Deployment treadmills"
  field hpa/treadmills '{.status.conditions[?(@.type=="AbleToScale")].status}' True
  prints '^[2-4]$' kubectl get deployment treadmills -o jsonpath='{.status.readyReplicas}'
}
# It compares the load with the request, and needs a moment to get the first numbers
knows_the_load() {
  finds_the_deployment
  field deployment/treadmills '{.spec.template.spec.containers[0].resources.requests.cpu}' 40m
  field hpa/treadmills '{.spec.minReplicas} {.spec.maxReplicas} {.spec.metrics[0].resource.target.averageUtilization}' "2 4 70"
  field hpa/treadmills '{.status.conditions[?(@.type=="ScalingActive")].status}' True
}

WITHIN=30 check 2 "The autoscaler finds its Deployment and keeps at least two Pods" finds_the_deployment
WITHIN=60 check 4 "It compares the load with a request of 40m" knows_the_load
