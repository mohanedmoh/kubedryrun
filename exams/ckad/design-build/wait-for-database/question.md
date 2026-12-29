In the namespace `library`, the application in the Deployment `catalogue` crashes if its database does not answer when it starts. The database is the Deployment `books-db`, behind the Service `books-db` on port `6379`. At the moment it is switched off: it has no replicas.

1. Add an init container named `wait-for-db` with the image `busybox:1.37` to the Deployment `catalogue`. It waits until the database accepts connections. The application may only start after that.
2. Then switch the database on, with `1` replica.

Do not change the container `catalogue`. In the end, its Pod must run without ever having crashed.
