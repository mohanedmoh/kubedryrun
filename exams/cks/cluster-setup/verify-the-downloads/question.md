Somebody has downloaded programs of Kubernetes `v1.37.0` for new machines, and not from the official address. They are in the folder `/opt/course/customs/programs` on the host. You do not need the cluster for this task.

The Kubernetes project publishes a SHA-512 checksum for every program. The folder `/opt/course/customs/published` has these checksums, in files such as `kubectl.sha512`.

1. Compare every program with its checksum, and delete those that somebody has changed.
2. Create the folder `/opt/course/customs/verified`, and move the others there as they are.
