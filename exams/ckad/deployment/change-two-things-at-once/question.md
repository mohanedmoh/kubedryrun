In the namespace `laundry`, the Deployment `machines` gets a new version. Its Pods must be replaced only once for all changes, so there is one new revision.

1. Pause the rollout of the Deployment.
2. Change the image to `nginx:1.29-alpine`, and give the container the environment variable `PROGRAM` with the value `wool`.
3. Let `kubectl rollout history` show `the wool program` as the reason of the new revision (`CHANGE-CAUSE`).
4. Let the rollout go on.

In the end, all `3` replicas must be ready with the new version.
