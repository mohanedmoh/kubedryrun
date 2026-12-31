# Without weights, only the testers ever see the new shop.
kubectl -n skatepark patch httproute shop --type=json --patch '
- op: add
  path: /spec/rules/0
  value:
    matches: [{headers: [{name: x-tester, value: "yes"}]}]
    backendRefs: [{name: shop-next, port: 8080}]
'
