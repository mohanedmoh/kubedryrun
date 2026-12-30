# The configuration of the kubelet names the folder
ssh worker sudo grep staticPodPath /var/lib/kubelet/config.yaml

# kubectl writes most of the file, and an editor would do for the probe
kubectl -n signalbox run beacon --image=nginx:1.29-alpine --port=80 --dry-run=client -o yaml |
  yq '.spec.containers[0].livenessProbe.httpGet = {"path": "/", "port": 80}' > beacon.yaml
ssh worker sudo tee /etc/kubelet.d/beacon.yaml < beacon.yaml

until kubectl -n signalbox get pods | grep beacon; do sleep 1; done
