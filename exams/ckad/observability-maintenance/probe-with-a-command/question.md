In the namespace `aqueduct`, the application in the Deployment `pumps` needs some time to start. When it has started, it creates the file `/tmp/running`. It removes the file when it is stuck and needs a restart. It has no web page that Kubernetes could ask.

Add two probes to the container `pumps`. Both run the command `cat /tmp/running` in the container, every `5` seconds:

- A liveness probe. After `2` failed tries in a row, Kubernetes restarts the container.
- A startup probe. It gives the application up to `60` seconds to start, and during that time Kubernetes does not restart it.

Wait until the rollout has finished.
