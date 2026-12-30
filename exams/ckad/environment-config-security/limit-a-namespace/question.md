Nobody should be able to use up the whole cluster from the namespace `university`.

1. Create a ResourceQuota named `campus` in it. All Pods together may request at most `1` CPU and `1Gi` of memory, and there may be at most `5` Pods.
2. Create a LimitRange named `room` for the containers in this namespace:
   - A container that sets nothing itself requests `100m` CPU and `64Mi` of memory, and gets at most `128Mi` of memory.
   - No container may get more than `256Mi` of memory.
