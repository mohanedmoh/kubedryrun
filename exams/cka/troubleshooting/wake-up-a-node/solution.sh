kubectl get nodes
ssh worker <<'END'
sudo journalctl -u kubelet --no-pager --lines=5
# It cannot find the certificate that its configuration names
sudo ls /etc/kubernetes/pki
sudo sed -i 's|/etc/kubernetes/pki/cluster-ca.crt|/etc/kubernetes/pki/ca.crt|' /var/lib/kubelet/config.yaml
sudo systemctl enable --now kubelet
sudo systemctl restart kubelet
END
kubectl wait node --all --for=condition=Ready --timeout=60s
