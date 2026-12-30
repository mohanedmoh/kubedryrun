# kubeadm can write the manifest again
echo scheduler > /opt/course/carousel/component.txt
sudo kubeadm init phase control-plane scheduler
