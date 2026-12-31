# This lets the operator change the Voyages, but still not their status.
kubectl -n shipyard patch role harbour-master --type=json --patch '
- {op: add, path: /rules/0/verbs/-, value: patch}
'
