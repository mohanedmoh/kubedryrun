# Port 10255 is closed, but on port 10250 everybody still runs commands in all Pods.
ssh worker <<'NODE'
sudo yq -i 'del(.readOnlyPort)' /var/lib/kubelet/config.yaml
sudo systemctl restart kubelet
until curl -sk https://127.0.0.1:10250/pods; do sleep 1; done
NODE
kubectl wait node --all --for=condition=Ready --timeout=60s
