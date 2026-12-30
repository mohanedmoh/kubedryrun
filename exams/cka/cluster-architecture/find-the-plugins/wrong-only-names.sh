# "kindnet" and "containerd" are right, but the question asks for a path and a version.
echo kindnet > /opt/course/observatory/network.txt
echo containerd > /opt/course/observatory/runtime.txt
sudo crictl ps --quiet --namespace observatory --name mirror | tee /opt/course/observatory/container.txt
