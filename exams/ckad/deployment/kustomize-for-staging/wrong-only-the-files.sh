mkdir -p /opt/course/opera/staging
cat > /opt/course/opera/staging/kustomization.yaml <<'YAML'
resources:
- ../base
namePrefix: staging-
namespace: opera
replicas:
- name: tickets
  count: 3
images:
- name: nginx
  newTag: 1.29-alpine
YAML
kubectl kustomize /opt/course/opera/staging
