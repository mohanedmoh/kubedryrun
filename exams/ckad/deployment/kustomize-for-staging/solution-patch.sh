mkdir -p /opt/course/opera/staging
cat > /opt/course/opera/staging/kustomization.yaml <<'YAML'
resources:
- ../base
namePrefix: staging-
namespace: opera
patches:
- patch: |
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: tickets
    spec:
      replicas: 3
      template:
        spec:
          containers:
          - name: web
            image: nginx:1.29-alpine
YAML
kubectl kustomize /opt/course/opera/staging | kubectl apply -f -
