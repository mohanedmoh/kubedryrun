# Init containers count too, so a look at the first container of each Pod is not enough
bad=$(kubectl -n dockyard get deployments -o json | jq -r '.items[] | select(.spec.template.spec |
    any(.containers[], .initContainers[]?; .securityContext.privileged)
    or any(.volumes[]?; .hostPath)
    or .hostPID).metadata.name')
echo "$bad"
# shellcheck disable=SC2086
kubectl -n dockyard scale deployment $bad --replicas=0
