Each hive in namespace `apiary` keeps its own records, and no two hives may share them.

Create a StatefulSet `hive` with `2` replicas, which uses the Service `hives` that is there already. Its Pods have the label `app=hive` and one container of image `busybox:1.37` with this command:

`sh -c 'echo "$HOSTNAME" > /comb/owner.txt && exec sleep infinity'`

Every Pod gets a volume of its own, mounted at `/comb`. The StatefulSet creates the claims itself: they are named `comb`, followed by the name of the Pod, and each asks for `50Mi` with access mode `ReadWriteOnce`.
