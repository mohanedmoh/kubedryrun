In the namespace `metro`, the Service `map` sends its requests to the `5` Pods of the Deployment `map-stable`.

Try a new version with a part of the users:

1. Create a Deployment named `map-canary` with the image `nginx:1.29-alpine`. Its Pods get requests from the Service `map` too.
2. About 20% of the requests go to the new version, and there are still `5` Pods in total.

Do not change the Service, or the image of `map-stable`.
