kubectl apply -f - <<'YAML'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: feedings.zoo.example.com
spec:
  group: zoo.example.com
  scope: Namespaced
  names:
    kind: Feeding
    plural: feedings
    singular: feeding
    shortNames: [feed]
  versions:
  - name: v1
    served: true
    storage: true
    schema:
      openAPIV3Schema:
        type: object
        required: [spec]
        properties:
          spec:
            type: object
            required: [animal, food, schedule]
            properties:
              animal:
                type: string
                description: Which animal is fed.
              food:
                type: string
                enum: [meat, fish, hay]
                description: What it gets.
              schedule:
                type: object
                required: [hour]
                description: When it is fed.
                properties:
                  hour:
                    type: integer
                    minimum: 0
                    maximum: 23
                    description: The hour of the day.
                  days:
                    type: array
                    items: {type: string}
                    description: The days of the week. Every day if this is empty.
YAML
kubectl wait --for=condition=Established crd/feedings.zoo.example.com --timeout=30s
# After a reset, it takes a moment until kubectl can explain the new resource, and not the one from before
explained=0
until [ $explained = 3 ]; do
  if kubectl explain feeding.spec.schedule >/dev/null 2>&1; then explained=$((explained + 1)); else explained=0; fi
  sleep 1
done
