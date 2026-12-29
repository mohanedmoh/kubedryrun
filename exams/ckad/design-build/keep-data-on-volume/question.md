In the namespace `archive`, the application in the Deployment `notes` writes to the folder `/data`. Everything in it is lost when the Pod is replaced.

1. Create a PersistentVolumeClaim named `notes-data`. It asks for `200Mi`, and one node may read and write it (`ReadWriteOnce`). Use the default storage class.
2. Change the Deployment so that the folder `/data` is on that volume.
