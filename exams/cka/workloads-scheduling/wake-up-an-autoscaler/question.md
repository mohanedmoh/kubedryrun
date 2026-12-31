In the namespace `gymnasium`, the HorizontalPodAutoscaler `treadmills` should keep between two and four Pods of the Deployment `treadmills`, depending on their load. But there is only ever one Pod, and `kubectl -n gymnasium get hpa` shows `<unknown>`.

Find out what is wrong, and repair it, so that the autoscaler knows the load and scales the Deployment. There is more than one mistake. A Pod usually needs about `40m` of CPU, so let it request that much.

Keep the names, the limits and the target of the autoscaler. Do not scale the Deployment by hand.
