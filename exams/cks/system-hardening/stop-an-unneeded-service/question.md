Something answers on TCP port `7777` of the node `worker`. Kubernetes does not use this port, and nobody else needs it. From the host, `ssh worker` takes you to that node.

1. Find out which systemd units are behind it. The port must be closed, and stay closed when the machine starts again.
2. Delete the files of these units, and the program that they start.

The node must stay `Ready`.
