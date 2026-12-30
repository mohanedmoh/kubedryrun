In the namespace `bank`, the Deployment `safe` gets its user and its code from the Secret `door`. The code has to change, but the Secret is immutable: Kubernetes refuses every change to it.

1. Create a new Secret named `door-2027`. Its `user` is the same as in the old Secret, and its `code` is `8817`. The new Secret is immutable too.
2. Change the Deployment, so that its container gets both values from the new Secret, as the environment variables `DOOR_USER` and `DOOR_CODE`.
3. Delete the old Secret.
