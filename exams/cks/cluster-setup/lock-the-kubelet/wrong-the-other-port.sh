ssh worker <<'NODE'
sudo yq -i '.authentication.anonymous.enabled = false | .authorization.mode = "Webhook"' /var/lib/kubelet/config.yaml
sudo systemctl restart kubelet
until curl -sk https://127.0.0.1:10250/pods; do sleep 1; done
NODE
kubectl wait node --all --for=condition=Ready --timeout=60s
