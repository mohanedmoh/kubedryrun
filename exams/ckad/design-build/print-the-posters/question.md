In the namespace `printshop`, six posters have to be printed, and each Pod prints one.

1. Create a Job named `posters` with the image `busybox:1.37`. Its container runs this command with `sh -c`: `echo "one poster from $HOSTNAME"`
   - `6` Pods have to finish successfully, and `3` of them run at the same time.
   - When Pods fail, Kubernetes tries again at most `2` times.
   - Kubernetes stops the whole Job if it takes longer than `90` seconds.
2. The CronJob `stamps` only runs at night. Start it now, as a Job named `stamps-now`.

In the end, both Jobs must have finished.
