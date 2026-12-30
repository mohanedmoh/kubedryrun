# The testers get the old shop most of the time, because their header has no rule of its own.
kubectl -n skatepark patch httproute shop --type=merge --patch '
spec:
  rules:
  - backendRefs:
    - {name: shop, port: 8080, weight: 90}
    - {name: shop-next, port: 8080, weight: 10}
'
