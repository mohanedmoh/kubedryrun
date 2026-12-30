# Many Pods have no init containers. The "?" takes care of them, otherwise the policy would refuse such Pods with an error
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
  - expression: >-
      (object.spec.containers + object.spec.?initContainers.orValue([]))
      .all(container, container.image.startsWith('registry.k8s.io/'))
    message: Only images from registry.k8s.io are allowed here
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
