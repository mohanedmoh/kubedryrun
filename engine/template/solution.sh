# Runs as the learner: no namespace is preset. This is what learners get to see.
kubectl -n NAMESPACE set image deployment/web nginx=nginx:1.29-alpine
kubectl -n NAMESPACE scale deployment/web --replicas=2
