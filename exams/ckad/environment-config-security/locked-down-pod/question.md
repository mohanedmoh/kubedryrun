In the namespace `vault`, create a Pod named `keeper` with one container. It uses the image `busybox:1.37` and runs the command `sleep infinity`.

Take away the rights that it does not need:

- It runs as the user `1000`.
- It has no Linux capabilities, and its processes cannot get more rights than they start with.
- Its root file system is read-only. Only the folder `/tmp` can be written to, on a volume that lives as long as the Pod.
