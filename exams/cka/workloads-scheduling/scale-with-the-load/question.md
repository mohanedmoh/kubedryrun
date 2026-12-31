In the namespace `bistro`, the Deployment `kitchen` has a single Pod. That is not enough at lunchtime.

1. Each Pod must request `50m` of CPU.
2. Create a HorizontalPodAutoscaler named `kitchen` for the Deployment. It keeps between `2` and `5` Pods and aims at `60` percent of the CPU that they request.
3. After the load has dropped, it waits `30` seconds before it removes Pods.
