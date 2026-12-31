One node of this cluster is `NotReady`. The Pods of the Deployment `lamp` in the namespace `lighthouse` wait for it. From the host, `ssh worker` takes you to that node.

1. Find out why the node does not work, and repair it.
2. The kubelet must also start by itself when the machine is restarted.

Both Pods of `lamp` must be ready. Do not change the Deployment.
