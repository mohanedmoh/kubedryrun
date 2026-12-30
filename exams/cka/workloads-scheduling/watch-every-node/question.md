In the namespace `watchtower`, a guard has to look after every node of the cluster.

1. Create a DaemonSet named `guard` with the image `busybox:1.37` and the label `app=guard` on its Pods. Its container runs the command `sh -c "hostname > /watch/guard; sleep infinity"`.
2. A Pod of it must run on every node, also on the control plane, and on nodes that join later.
3. The folder `/watch` in the container is the folder `/var/lib/watchtower` of the node. If a node does not have it, it gets created.
4. When the DaemonSet gets a new version, a Pod is only replaced after somebody has deleted it.
