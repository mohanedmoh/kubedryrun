In the namespace `bakery`, the Deployment `oven` writes its log to the file `/var/log/oven/oven.log` inside its container `oven`. That is why `kubectl logs` shows nothing.

Add a second container named `log` to the Deployment:

- It uses the image `busybox:1.37` and keeps printing the content of that log file, so that `kubectl logs` shows it for the container `log`.
- Both containers share the folder `/var/log/oven` through a volume that lives as long as the Pod.

Do not change what the container `oven` does.
