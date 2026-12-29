In the namespace `postoffice`, the Pods of the Deployment `sorter` keep crashing.

1. Write the error message that the container prints before it stops to the file `/opt/course/postoffice/error.txt`.
2. Fix the Deployment. The missing value is in the ConfigMap `sorter-settings`, and the container must get it from there.

Do not change the command of the container.
