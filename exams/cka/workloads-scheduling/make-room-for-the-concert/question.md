In the namespace `orchestra`, the Pod of the Deployment `concert` stays `Pending`. It needs the port `7070` of the node, but the Deployment `rehearsal` has that one already. The concert is more important, so the rehearsal has to wait.

1. Create a PriorityClass named `orchestra-concert` with the value `100000`. Pods that name no class must not get it.
2. Let the Pods of the Deployment `concert` use it, so that the scheduler makes room for them.

Do not change, stop or delete the Deployment `rehearsal`. Its Pod will stay `Pending` until the port is free again.
