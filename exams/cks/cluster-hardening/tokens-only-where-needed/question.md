By default, every Pod gets a token for the API server, and a stolen token is a way into the cluster. Tidy up in the namespace `letterbox`:

1. The Deployment `sorter` runs with the ServiceAccount `sorter` and never talks to the API server. Its Pods must not have a token any more. They keep their ServiceAccount.
2. New Pods that name no ServiceAccount must not get a token by themselves either.
3. The Deployment `courier` shows a token to another program, the parcel desk. Its Pods must have no token for the API server. Instead, they get one with the audience `parcel-desk` that is valid for `3600` seconds, in the file `/var/run/secrets/parcel/token`.

The Pods of both Deployments must be ready in the end.
