In the namespace `nursery`, the Deployment `plants` should have `3` Pods, but it has none.

1. Find out why, and look at the limits that the namespace has.
2. The container needs at least `64Mi` of memory and must never use more than `128Mi`. Set exactly these two values. Give each Pod as much CPU as the namespace allows if all three get the same share.

All `3` Pods must be ready. Do not change the ResourceQuota.
