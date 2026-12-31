In a cloud, every machine can ask the address `169.254.169.254` for its own credentials, and so can the Pods on it. The address answers in this cluster too:

```
kubectl -n outpost exec deployment/shop -- wget -qO- 169.254.169.254/latest/meta-data/
```

The namespace `outpost` runs the Deployments `shop`, `stock` and `agent`, and only `agent` needs this. Create one or more NetworkPolicies in `outpost`:

- The Pods with the label `app=agent` still reach `169.254.169.254`. No other Pod of the namespace does.
- All of them still reach everything else, inside and outside of the namespace, also by name.

Leave the Deployments as they are.
