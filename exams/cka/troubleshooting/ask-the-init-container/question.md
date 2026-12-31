In the namespace `stables`, the Pod of the Deployment `coach` never gets as far as its application.

1. Find the container that stops the Pod, and write its error message to the file `/opt/course/stables/error.txt`.
2. Repair the cause in the ConfigMap `plan`. The right number is `4`.

Do not change the Deployment. In the end its Pod must be ready.
