In the namespace `monastery`, the Pod of the Deployment `scribe` cannot find the Service `scrolls`: `wget http://scrolls` says `bad address` there. In the Pod `reader`, the same command works.

Find out what is different about the Pod of `scribe`, and change its Deployment, so that it finds Services by their names too.

- The Pod has to stay on the network of its node, because it reads the traffic there.
- Do not write any IP address into the Deployment.
