# The Pod of scribe asks the name server of the node, which knows nothing about Services
kubectl -n monastery exec deployment/scribe -- cat /etc/resolv.conf
kubectl -n monastery exec reader -- cat /etc/resolv.conf

# On the network of the node, the usual ClusterFirst counts as Default
kubectl -n monastery patch deployment scribe --patch '{"spec": {"template": {"spec": {"dnsPolicy": "ClusterFirstWithHostNet"}}}}'
kubectl -n monastery rollout status deployment scribe --timeout=60s
kubectl -n monastery exec deployment/scribe -- wget -qO- http://scrolls
