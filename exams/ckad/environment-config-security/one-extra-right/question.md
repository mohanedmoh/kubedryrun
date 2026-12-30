In the namespace `tunnel`, the container `digger` of the Deployment `digger` crashes. It wants to add an IP address inside its Pod, and Linux does not allow that without the capability `NET_ADMIN`.

Change the Deployment, so that the container has the capability `NET_ADMIN`, and no other capability. It must not be privileged.

In the end, its Pod must be ready.
