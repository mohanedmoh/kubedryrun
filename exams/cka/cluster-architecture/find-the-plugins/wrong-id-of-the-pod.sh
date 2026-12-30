# In the runtime, a Pod has an ID of its own, and so has each of its containers.
echo /etc/cni/net.d/10-kindnet.conflist > /opt/course/observatory/network.txt
sudo crictl version | awk '/^Runtime(Name|Version):/ { print $2 }' | paste -s -d ' ' > /opt/course/observatory/runtime.txt
sudo crictl pods --quiet --name telescope | tee /opt/course/observatory/container.txt
