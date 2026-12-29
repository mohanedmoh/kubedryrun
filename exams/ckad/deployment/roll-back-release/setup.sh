kubectl create deployment tickets --image=nginx:1.28-alpine --replicas=3
kubectl rollout status deployment/tickets --timeout=60s
kubectl set image deployment/tickets nginx=nginx:1.29-alpine
kubectl rollout status deployment/tickets --timeout=60s
kubectl set image deployment/tickets nginx=nginx:1.29-alpnie # lint: broken image
