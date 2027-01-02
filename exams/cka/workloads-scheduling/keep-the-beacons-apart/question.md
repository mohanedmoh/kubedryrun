If a node fails, the headland must not lose both of its beacons at once.

Create a Deployment `beacon` in namespace `headland` with `2` replicas of image `nginx:1.28-alpine`. Its Pods have the label `app=beacon`.

Two of these Pods must **never** run on the same node, even if that means one of them cannot run. Use Pod anti-affinity for this. The cluster has one node for your Pods, so one Pod runs and the other one waits.
