In the namespace `choir`, each Pod of the StatefulSet `singers` must reach every other one by its name. From `singers-0`, the address `http://singers-1.singers:8080` should lead to the second Pod, but this name does not exist yet.

1. Create what is missing, without a change to the StatefulSet. The name `singers` alone must lead directly to the addresses of all three Pods. It must not have an address of its own.
2. Write the full DNS name of the Pod `singers-2`, as it is known in the whole cluster, to the file `/opt/course/choir/name.txt`.
