This cluster has the service mesh Istio. Each Pod in the namespaces `piazza` and `piazza-market` has a sidecar, so these Pods can encrypt what they send to each other with mutual TLS. But they still accept connections without encryption too: the Pod `tourist` in the namespace `piazza-outside` has no sidecar, and it can read the page at `http://fountain.piazza`.

1. All Pods in the namespace `piazza` must accept only connections with mutual TLS. This includes Pods that somebody creates there later.
2. The Pod `cafe` in the namespace `piazza` must still reach `http://fountain`.
3. The Pods in all other namespaces go on as before. The `tourist` must still be able to read `http://stall.piazza-market`.

Do not change the Pods, the Services or the installation of Istio.
