The Deployment `monkeys` in the namespace `menagerie` runs programs of strangers, on the same Linux kernel as everything else. The sandbox gVisor has a kernel of its own for each Pod. Its programs are already on the node `worker`, but containerd does not know them yet. From the host, `ssh worker` takes you to that node.

1. On `worker`, add a runtime named `runsc` with the `runtime_type` `io.containerd.runsc.v1` to the settings of containerd, in the file `/etc/containerd/config.toml`. All other settings stay as they are.
2. Create a RuntimeClass named `gvisor` for this runtime.
3. Let the Deployment `monkeys` use it. Its Pod must be ready.

The Deployment `keeper` is our own program and keeps the usual runtime.

You can test it with `dmesg`. In a Pod with gVisor it shows how this kernel starts: `kubectl -n menagerie exec deployment/monkeys -- dmesg`
