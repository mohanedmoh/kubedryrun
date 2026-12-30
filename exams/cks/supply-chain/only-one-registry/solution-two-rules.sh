# One rule for each kind of container. The policy chooses the namespaces, and the binding takes all of them
kubectl apply -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: shipyard-registry
spec:
  failurePolicy: Fail
  matchConstraints:
    namespaceSelector:
      matchExpressions:
      - key: images
        operator: In
        values: [checked]
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["*"]
      operations: [CREATE]
      resources: [pods]
  validations:
  - expression: "!object.spec.containers.exists(c, !c.image.startsWith('registry.k8s.io/'))"
  - expression: "!has(object.spec.initContainers) || object.spec.initContainers.all(c, c.image.matches('^registry[.]k8s[.]io/'))"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: shipyard-registry
spec:
  policyName: shipyard-registry
  validationActions: [Deny, Audit]
YAML
