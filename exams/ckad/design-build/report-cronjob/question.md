In the namespace `accounting`, create a CronJob named `sales-report`:

- It runs every 15 minutes, in a container with the image `busybox:1.37`.
- It prints the content of the file `/reports/today.txt`. The file comes from the existing ConfigMap `sales`, mounted at `/reports`.
- A new run never starts while the last one is still running.
- Kubernetes keeps the last `2` successful Jobs and the last `4` failed ones.
- Kubernetes stops a run that takes longer than `30` seconds.
