# Most clusters use this folder, but the kubelet of this machine does not look there.
kubectl -n signalbox run beacon --image=nginx:1.29-alpine --port=80 --dry-run=client -o yaml |
  yq '.spec.containers[0].livenessProbe.httpGet = {"path": "/", "port": 80}' > beacon.yaml
ssh worker 'sudo mkdir -p /etc/kubernetes/manifests; sudo tee /etc/kubernetes/manifests/beacon.yaml' < beacon.yaml
