The file `/opt/course/marina/app.yaml` on the host was written for an old version of Kubernetes. This cluster refuses parts of it.

1. Change the file so that the cluster accepts it. The application must stay the same: change only what the new versions of the API ask for.
2. Create everything from the file in the namespace `marina`.

At the end, `curl http://marina.localhost` on the host shows the start page of nginx, and every other path reaches the application too.
