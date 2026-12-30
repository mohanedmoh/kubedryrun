In the namespace `circus`, the applications `web`, `api` and `db` each have a Pod with the label `app` and a Service with the same name. There is also a Pod `visitor`. At the moment, every Pod can connect to every other one.

Create NetworkPolicies in the namespace, so that its Pods only accept these connections:

- The Pod `api` accepts connections from `web`, on port `80`.
- The Pod `db` accepts connections from `api`, on port `6379`.

All other connections to Pods in the namespace `circus` are blocked, also to Pods that somebody creates later. Do not change the Pods or the Services.
