cd /opt/course/customs || exit
changed_ones_are_gone() {
  must_fail test -e programs/kubectl -o -e verified/kubectl
  must_fail test -e programs/kube-scheduler -o -e verified/kube-scheduler
}
# The programs of this host are the originals
others_are_verified() {
  cmp /usr/bin/kubeadm verified/kubeadm
  cmp /usr/bin/kubelet verified/kubelet
  prints '^kubeadm kubelet $' sh -c 'ls verified | tr "\n" " "'
}

check 2 "The programs that somebody has changed are gone" changed_ones_are_gone
check 3 "The folder verified has all the others, and nothing else" others_are_verified
