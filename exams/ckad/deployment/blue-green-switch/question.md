In the namespace `harbour`, the Service `ferry` sends all requests to the Deployment `ferry-blue`. A new version is ready to go live.

1. Create a Deployment `ferry-green` like `ferry-blue`, but with the image `nginx:1.29-alpine` and the label `version: green` instead of `version: blue`. It has `2` replicas.
2. When it is ready, switch the Service `ferry` so that all requests go to `ferry-green`.

`ferry-blue` must keep running, so that a switch back is possible at any time.
