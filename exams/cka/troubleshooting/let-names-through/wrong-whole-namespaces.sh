# An empty podSelector allows all Pods of the own namespace too.
kubectl -n aviary patch networkpolicy feeder --type=json --patch '
- op: add
  path: /spec/egress/-
  value:
    to:
    - podSelector: {}
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
'
