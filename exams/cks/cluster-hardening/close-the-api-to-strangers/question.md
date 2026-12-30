Parts of this cluster can be read by everybody, also without a login. Try it on the host with `curl -k https://127.0.0.1:6443/api/v1/nodes`.

For the API server, somebody without a login is the user `system:anonymous` in the group `system:unauthenticated`. Find every RoleBinding and every ClusterRoleBinding that gives rights to one of them, and take these rights away.

- Kubernetes itself needs two of these bindings: `system:public-info-viewer`, and `kubeadm:bootstrap-signer-clusterinfo` in the namespace `kube-public`. Leave them as they are.
- The group `tollgate-developers` must keep its rights in the namespace `tollgate`.
