A new cluster will have three control planes, with etcd on each of them. A load balancer in front of them has the name `api.summit.example` and the port `6443`. Prepare it here. Do not create it.

1. Write a configuration for `kubeadm` to the file `/opt/course/summit/kubeadm.yaml`. The new cluster has the same Kubernetes version as this one. Its Pods get addresses from `10.50.0.0/16`, its Services from `10.60.0.0/16`, and everybody reaches its API through the load balancer.
2. Write the names of all images that `kubeadm` needs with this configuration to the file `/opt/course/summit/images.txt`.
3. Write the command that creates the first control plane with this configuration to the file `/opt/course/summit/first.sh`. It must also upload the certificates, so that the other two control planes can join without anybody copying files.
