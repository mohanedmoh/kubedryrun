# The kubelet is new, but nothing has upgraded the control plane.
new=/opt/course/foundry/v1.37.4
sudo systemctl stop kubelet
sudo cp $new/kube{adm,let,ctl} /usr/bin/
sudo systemctl start kubelet
