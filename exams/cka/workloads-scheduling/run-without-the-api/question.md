A small web server must run on the machine `worker`, even while the API server does not answer. So the kubelet of that machine has to start it by itself. From the host, `ssh worker` takes you there.

1. Find out in which folder this kubelet looks for Pods to start. Do not change its configuration.
2. Let it start a Pod named `beacon` in the namespace `signalbox`, with one container and the image `nginx:1.29-alpine`.
3. Give the container a liveness probe that opens the path `/` on port `80` with HTTP.
