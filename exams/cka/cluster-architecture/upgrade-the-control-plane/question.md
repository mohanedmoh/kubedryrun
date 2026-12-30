This cluster runs Kubernetes `v1.37.0`. Upgrade its control plane to `v1.37.4`. The machine `worker` has its turn another day, so leave it as it is.

There are no packages for this machine. You find the new `kubeadm`, `kubelet` and `kubectl` in the folder `/opt/course/foundry/v1.37.4`, and the old ones in `/usr/bin`.

1. Upgrade the control plane with the new `kubeadm`. If it complains about `SystemVerification`, ignore this one check: the machine is a container, and that check cannot work there.
2. Move the Pods away from the node of the control plane, and replace its kubelet and `kubectl`.
3. In the end the node must be ready and accept Pods as before.
