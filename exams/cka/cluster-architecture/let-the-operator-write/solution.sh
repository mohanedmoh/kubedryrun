# cannot patch resource "voyages/status" in API group "shipyard.example.com"
kubectl -n shipyard logs deployment/harbour-master --tail=2

# The status has rights of its own. In the exam, kubectl edit does the same
kubectl -n shipyard patch role harbour-master --type=json --patch '
- op: add
  path: /rules/-
  value:
    apiGroups: [shipyard.example.com]
    resources: [voyages/status]
    verbs: [patch]
'
kubectl -n shipyard get voyages
