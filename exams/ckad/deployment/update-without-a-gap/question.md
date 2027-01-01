The Deployment `ferry` in namespace `jetty` runs `4` ticket servers, and it needs a new version. At the last update there were too few of them for a moment.

1. Set the update strategy of `ferry` so that during an update fewer than `4` Pods are never available, and at most `1` Pod more than `4` exists.
2. Then update its image to `nginx:1.29-alpine` and wait until the update has finished.
