In the namespace `dairy`, the application in the Deployment `cheese` wants to list all Deployments of its namespace, but Kubernetes refuses it. There are already a Role and a RoleBinding named `cheese` for it, but both have a mistake.

1. Write the error message from the log of the application to the file `/opt/course/dairy/error.txt`.
2. Correct the Role and the RoleBinding, so that the application may list the Deployments in its namespace. It gets no other rights.

Do not change the Deployment.
