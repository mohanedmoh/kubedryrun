In the namespace `toyshop`, the Deployment `window` runs a web server with `2` replicas. Each Pod should show a page of its own, which has to be written before the web server starts.

Change the Deployment:

- Add an init container named `page` with the image `busybox:1.37`. It writes a file `index.html` with the text `Toys from`, followed by the name of its Pod, for example `Toys from window-7d4b9c5f6-x2x8k`.
- The init container and the container `nginx` share a volume that lives as long as the Pod. The container `nginx` finds the file there, in the folder `/usr/share/nginx/html`.

Wait until the rollout has finished.
