Somebody deleted the claim `photos` in the namespace `attic`. Its data is still on the PersistentVolume `attic-disk`, but the Pod of the Deployment `album` cannot start without the claim.

1. Make the volume available for a new claim.
2. Create the claim `photos` again, so that it gets exactly this volume.

The Pod of `album` must be ready and find the old file `/photos/list.txt`. Do not change the Deployment.
