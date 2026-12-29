sed -i 's/1.28-alpine/1.29-alpine/; s/replicas: 1/replicas: 3/' /opt/course/opera/base/deployment.yaml
mkdir -p /opt/course/opera/staging
cat > /opt/course/opera/staging/kustomization.yaml <<'YAML'
resources:
- ../base
namePrefix: staging-
namespace: opera
YAML
kubectl apply -k /opt/course/opera/staging
