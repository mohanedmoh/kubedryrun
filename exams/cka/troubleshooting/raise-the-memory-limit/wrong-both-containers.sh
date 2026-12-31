# Without --containers, the command changes both.
echo stones > /opt/course/quarry/container.txt
kubectl -n quarry set resources deployment crusher --requests=memory=64Mi --limits=memory=128Mi
kubectl -n quarry rollout status deployment crusher --timeout=60s
