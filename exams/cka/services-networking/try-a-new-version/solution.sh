kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: shop
  namespace: skatepark
spec:
  parentRefs:
  - name: skatepark
  hostnames: [skatepark.localhost]
  rules:
  - matches:
    - headers:
      - name: x-tester
        value: "yes"
    backendRefs:
    - name: shop-next
      port: 8080
  - backendRefs:
    - name: shop
      port: 8080
      weight: 9
    - name: shop-next
      port: 8080
      weight: 1
YAML
