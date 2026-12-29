In the namespace `clinic`, the Deployment `portal` runs a web application that answers on port `80`. It has two pages for Kubernetes: `/ready` works when it can take requests, and `/alive` works as long as it does not need a restart.

Add two HTTP probes to the container `portal`:

- A readiness probe on `/ready`, every `5` seconds.
- A liveness probe on `/alive`, every `10` seconds. It starts `15` seconds after the container.

Wait until the rollout has finished.
