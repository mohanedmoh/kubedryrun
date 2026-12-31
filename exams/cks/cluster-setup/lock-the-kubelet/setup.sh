ssh worker sudo bash -s <<'NODE'
yq -i '.authentication.anonymous.enabled = true | .authorization.mode = "AlwaysAllow" | .readOnlyPort = 10255' /var/lib/kubelet/config.yaml
systemctl restart kubelet
until curl -s --max-time 2 http://127.0.0.1:10255/healthz; do sleep 0.5; done
NODE
kubectl wait node --all --for=condition=Ready --timeout=60s
