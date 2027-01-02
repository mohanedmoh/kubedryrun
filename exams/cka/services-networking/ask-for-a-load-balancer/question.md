The Deployment `booth` in namespace `boxoffice` sells tickets on port `80`. It will move to a cloud later, where a load balancer sends visitors to it.

1. Create a Service `booth` of type `LoadBalancer` for its Pods, which listens on port `8080`.
2. Write what the column `EXTERNAL-IP` shows for this Service into `/opt/course/boxoffice/external-ip.txt`. This cluster has nothing that creates load balancers.
