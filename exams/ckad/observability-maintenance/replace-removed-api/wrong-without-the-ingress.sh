sed -i 's|apps/v1beta2|apps/v1|; /networking.k8s.io/,$d' /opt/course/marina/app.yaml
kubectl -n marina apply -f /opt/course/marina/app.yaml
kubectl -n marina rollout status deployment ferries --timeout=60s
