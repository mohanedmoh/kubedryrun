kubectl wait crd voyages.shipyard.example.com --for=condition=Established --timeout=30s
kubectl apply -f - <<'YAML'
apiVersion: shipyard.example.com/v1
kind: Voyage
metadata:
  name: aurora
spec:
  destination: Reykjavik
---
apiVersion: shipyard.example.com/v1
kind: Voyage
metadata:
  name: beatrice
spec:
  destination: Bergen
YAML
