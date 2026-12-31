The node of the machine `worker` has just got a cooling system. From now on it belongs to the Deployment `freezer` in the namespace `fishmarket` alone.

1. The Pod of `freezer` waits for a node with the label `cooling=yes`. Give the node this label.
2. Reserve the node with a taint of the key `cooling` and the value `yes`. Pods that do not tolerate it must not come to this node any more, and those that are already there have to leave. `freezer` tolerates it.

At the end, both Pods of the Deployment `flowers` must be ready on the other node. Do not change the two Deployments.
