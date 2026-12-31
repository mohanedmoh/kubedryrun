In the namespace `vineyard`, the Deployment `cellar` keeps its data on the claim `barrels`. The Deployment `press` waits for the claim `labels`, which does not exist yet.

1. The volume of `barrels` would be deleted together with the claim. Change the volume, so that it stays. Its data must not get lost.
2. The files for `press` are already on the node, in the folder `/opt/course/vineyard/labels`. Create a PersistentVolume named `vineyard-labels` for this folder. It is a `hostPath` volume with `100Mi`, the access mode `ReadWriteOnce` and the class `vineyard`.
3. Create the claim `labels`, so that it gets the volume `vineyard-labels`.

In the end the Pod of `press` must be ready. Do not change the two Deployments.
