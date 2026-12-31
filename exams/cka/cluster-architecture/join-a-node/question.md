The machine `worker` should become a node of this cluster. The container runtime, the kubelet and `kubeadm` are installed there, but nobody has prepared the machine yet. From the host, `ssh worker` takes you to it.

1. Kubernetes only works if the kernel forwards IPv4 packets. Switch that on, in a way that also lasts after a restart of the machine.
2. Join the machine to the cluster with `kubeadm`. If `kubeadm` complains about `SystemVerification`, ignore this one check: the machine is a container, and that check cannot work there.
3. Give the new node the label `disk=ssd`.

The Pods of the Deployment `reapers` in the namespace `harvest` wait for this node.
