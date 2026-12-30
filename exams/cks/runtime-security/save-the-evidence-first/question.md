The Deployments in the namespace `workshop` are all made in the same way, and their containers must only run the web server `httpd`. In one of them, however, a second program runs all the time. The Deployments do not show it at first sight, but the processes do.

1. Find the Deployment. Save the list of all processes in its container in the file `/opt/course/workshop/processes.txt`. Do this first, because the evidence is gone as soon as the Pod is gone.
2. Scale this Deployment to `0`.

The other Deployments go on running.
