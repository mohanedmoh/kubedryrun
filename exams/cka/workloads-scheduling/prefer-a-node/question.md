In the namespace `newsroom`, the Pods of the Deployment `press` do not start. They insist on a node with the label `disk=ssd`, and this cluster has none.

1. Change the Deployment. Its Pods prefer a node with this label, and run on another one if there is none.
2. Create a PriorityClass named `newsroom-urgent` with the value `1000`, and use it for these Pods. The priority of all other Pods must stay as it is.

Both Pods must be ready. Do not change the node.
