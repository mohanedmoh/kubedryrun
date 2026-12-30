# registry.k8s.io.example.com starts with registry.k8s.io too, and belongs to somebody else.
kubectl apply -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: drydock-registry
spec:
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: [v1]
      operations: [CREATE, UPDATE]
      resources: [pods]
  validations:
  - expression: object.spec.containers.all(c, c.image.startsWith('registry.k8s.io')) && (!has(object.spec.initContainers) || object.spec.initContainers.all(c, c.image.startsWith('registry.k8s.io')))
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: drydock-registry
spec:
  policyName: drydock-registry
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        images: checked
YAML
