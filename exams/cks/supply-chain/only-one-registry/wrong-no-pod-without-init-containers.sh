# Most Pods have no init containers. For them this rule ends with an error, and the API server refuses them.
kubectl apply -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: shipyard-registry
spec:
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: [v1]
      operations: [CREATE, UPDATE]
      resources: [pods]
  validations:
  - expression: object.spec.containers.all(c, c.image.startsWith('registry.k8s.io/')) && object.spec.initContainers.all(c, c.image.startsWith('registry.k8s.io/'))
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: shipyard-registry
spec:
  policyName: shipyard-registry
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        images: checked
YAML
