kubectl apply -f - <<'YAML'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: lanterns.festival.example.com
spec:
  group: festival.example.com
  scope: Namespaced
  names:
    plural: lanterns
    singular: lantern
    kind: Lantern
    shortNames: [lt]
  versions:
  - name: v1
    served: true
    storage: true
    additionalPrinterColumns:
    - name: Color
      type: string
      jsonPath: .spec.color
    schema:
      openAPIV3Schema:
        type: object
        required: [spec]
        properties:
          spec:
            type: object
            required: [color]
            properties:
              color:
                type: string
              brightness:
                type: integer
                minimum: 1
                maximum: 10
YAML
kubectl wait crd lanterns.festival.example.com --for=condition=Established --timeout=30s
kubectl apply -f - <<'YAML'
apiVersion: festival.example.com/v1
kind: Lantern
metadata:
  name: north
  namespace: festival
spec:
  color: red
  brightness: 7
YAML
