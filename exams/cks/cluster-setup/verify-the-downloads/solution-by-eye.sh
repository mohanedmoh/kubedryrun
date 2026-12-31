cd /opt/course/customs || exit
for program in kubeadm kubectl kubelet kube-scheduler; do
  sha512sum programs/$program
  cat published/$program.sha512
  echo
done
mkdir verified
mv programs/kubeadm programs/kubelet verified
rm -r programs
