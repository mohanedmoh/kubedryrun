# One of the containers has "Reason: OOMKilled" in its last state
kubectl -n quarry describe pods
echo stones > /opt/course/quarry/container.txt

kubectl -n quarry set resources deployment crusher --containers=stones --requests=memory=64Mi --limits=memory=128Mi
kubectl -n quarry rollout status deployment crusher --timeout=60s
