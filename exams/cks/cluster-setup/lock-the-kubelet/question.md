The kubelet on the node `worker` answers everybody who asks: it shows its Pods and runs commands in them, without a login. From the host, `ssh worker` takes you to that node.

Change the configuration of this kubelet, `/var/lib/kubelet/config.yaml`:

1. Requests without a login are refused.
2. For all other requests, the kubelet asks the API server whether they are allowed.
3. The port `10255`, which needs no login at all, is closed.

The node must be `Ready` in the end, and `kubectl logs` must work for its Pods, such as `sentry` in the namespace `bastion`.
