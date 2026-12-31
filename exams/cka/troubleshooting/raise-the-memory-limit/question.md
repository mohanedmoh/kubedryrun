In the namespace `quarry`, the Pod of the Deployment `crusher` has two containers. One of them is stopped again and again, because it uses more memory than it is allowed to.

1. Write the name of this container to the file `/opt/course/quarry/container.txt`.
2. Change the Deployment: this container requests `64Mi` of memory, and its limit is `128Mi`. That is enough for it.

The other container keeps its settings. The Pod must be ready.
