Kubernetes leaves the network and the containers to other programs. Find out which ones this cluster uses. You need `sudo` on the host for a part of this.

1. Write the path of the configuration file of the network plugin (CNI) to the file `/opt/course/observatory/network.txt`.
2. Write the name and the version of the container runtime to the file `/opt/course/observatory/runtime.txt`, in one line.
3. The Pod `telescope` runs in the namespace `observatory`. Write the ID that its container has in the container runtime to the file `/opt/course/observatory/container.txt`.
