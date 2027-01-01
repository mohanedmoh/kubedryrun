Claims that name no class should from now on get their volumes from a new class.

1. Create a StorageClass `dyehouse-fast` with the provisioner `rancher.io/local-path` and the volume binding mode `WaitForFirstConsumer`.
2. Make it the **only** default class of the cluster. Keep the class `standard`.
3. Then create a claim `linen` in namespace `dyehouse` that asks for `50Mi` with access mode `ReadWriteOnce` and names no class.

The claim stays `Pending`, because no Pod uses it.
