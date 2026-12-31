cpu_target() {
  kubectl get hpa kitchen -o json |
    jq -r '.spec.metrics[] | select(.type == "Resource" and .resource.name == "cpu") | .resource.target.averageUtilization'
}
limits_are_right() {
  field hpa/kitchen '{.spec.scaleTargetRef.kind} {.spec.scaleTargetRef.name}' "Deployment kitchen"
  field hpa/kitchen '{.spec.minReplicas} to {.spec.maxReplicas}' "2 to 5"
  prints '^60$' cpu_target
}
# It can only compare the load with a request, and it needs a moment to get the first numbers
it_works() {
  field deployment/kitchen '{.spec.template.spec.containers[0].resources.requests.cpu}' 50m
  prints '^[2-5]$' kubectl get deployment kitchen -o jsonpath='{.status.readyReplicas}'
  field hpa/kitchen '{.status.conditions[?(@.type=="ScalingActive")].status}' True
}

check 2 "The autoscaler keeps 2 to 5 Pods and aims at 60 percent" limits_are_right
check 2 "It waits 30 seconds before it removes Pods" field hpa/kitchen '{.spec.behavior.scaleDown.stabilizationWindowSeconds}' 30
WITHIN=60 check 3 "It knows the load of the Pods and scales the Deployment" it_works
