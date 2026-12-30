In the namespace `greenhouse`, the Deployment `tomatoes` has no Pod that runs. Kubernetes evicts them from the node of the machine `worker`, and new ones stay `Pending`. The machine has plenty of free memory. From the host, `ssh worker` takes you to it.

1. Find out why the node believes that it has too little memory, and repair it.
2. The kubelet should still protect the machine: it evicts Pods when less than `200Mi` of memory is available.

Both Pods of `tomatoes` must be ready. Do not change the Deployment.
