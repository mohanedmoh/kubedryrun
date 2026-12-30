In the namespace `pottery`, the Deployment `kiln` waits for a claim that does not exist yet. The data on its volume must stay when somebody deletes the claim.

1. Create a StorageClass named `pottery-keep`. It uses the same provisioner as the class that the cluster already has. It keeps a volume when its claim is deleted, and it only makes a volume when a Pod needs it.
2. Create the claim `glazes` with this class. It asks for `50Mi` with the access mode `ReadWriteOnce`.

The Pod of `kiln` must be ready. Do not change the class that is already there.
