sudo find /etc/cni/net.d -name '*.conflist' | tee /opt/course/observatory/network.txt
sudo crictl version | awk '/^Runtime(Name|Version):/ { print $2 }' | paste -s -d ' ' > /opt/course/observatory/runtime.txt
kubectl -n observatory describe pod telescope | awk '/Container ID:/ { print $3 }' > /opt/course/observatory/container.txt
