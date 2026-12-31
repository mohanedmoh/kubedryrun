The machine `worker` needs new memory, so its node must be empty.

1. Make sure that no new Pod gets this node, and move all Pods away from it. The Pods of DaemonSets may stay.
2. The Pod `guest` in the namespace `ballroom` belongs to nobody, so it cannot be moved. Write its YAML to the file `/opt/course/ballroom/guest.yaml`, and delete it.

All Pods of the Deployment `dancers` in the namespace `ballroom` must be ready again at the end. The node stays a part of the cluster.
