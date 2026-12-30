The Deployment `samples` in the namespace `laboratory` runs programs that strangers send in. They must not run in the same way as our own programs.

On this host, containerd has a second runtime besides `runc`. Find its name in the file `/etc/containerd/config.toml`.

1. Create the RuntimeClass `laboratory-sandbox` for this second runtime.
2. Let the Deployment `samples` use it. Its Pod must be ready.

The Deployment `scales` is our own program and keeps the usual runtime.
