# The policy allows the connection, but not the question for the address of "seeds". CoreDNS answers it on port 53
kubectl -n kube-system get pods --show-labels -l k8s-app=kube-dns
# In the exam, kubectl edit does the same
kubectl -n aviary patch networkpolicy feeder --type=json --patch '
- op: add
  path: /spec/egress/-
  value:
    to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - {port: 53, protocol: UDP}
    - {port: 53, protocol: TCP}
'
kubectl -n aviary exec deployment/feeder -- wget -qO- -T 5 http://seeds
