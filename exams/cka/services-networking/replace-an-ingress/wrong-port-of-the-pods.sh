# A backendRef names the port of the Service. The Pods listen on another one.
kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: planetarium
  namespace: planetarium
spec:
  gatewayClassName: traefik
  listeners:
  - name: http
    protocol: HTTP
    port: 80
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: planetarium
  namespace: planetarium
spec:
  parentRefs:
  - name: planetarium
  hostnames: [planetarium.localhost]
  rules:
  - matches:
    - path: {type: PathPrefix, value: /tickets}
    backendRefs:
    - name: tickets
      port: 80
  - matches:
    - path: {type: PathPrefix, value: /}
    backendRefs:
    - name: shows
      port: 8080
YAML
kubectl -n planetarium delete ingress planetarium
