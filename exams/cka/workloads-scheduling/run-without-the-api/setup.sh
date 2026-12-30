ssh worker sudo bash -s <<'END'
mkdir /etc/kubelet.d
sed -i 's|^staticPodPath:.*|staticPodPath: /etc/kubelet.d|' /var/lib/kubelet/config.yaml
grep -qx 'staticPodPath: /etc/kubelet.d' /var/lib/kubelet/config.yaml
systemctl restart kubelet
END
kubectl wait node --all --for=condition=Ready --timeout=60s
