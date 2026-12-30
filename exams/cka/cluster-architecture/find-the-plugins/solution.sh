sudo ls /etc/cni/net.d
echo /etc/cni/net.d/10-kindnet.conflist > /opt/course/observatory/network.txt

kubectl get node -o wide
kubectl get node -o jsonpath='{.items[0].status.nodeInfo.containerRuntimeVersion}' > /opt/course/observatory/runtime.txt

sudo crictl ps
sudo crictl ps --quiet --namespace observatory --name mirror | tee /opt/course/observatory/container.txt
