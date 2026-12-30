# The volume of the Pod is a folder on the node
pod=$(kubectl -n funfair get pod tickets -o jsonpath='{.metadata.uid}')
sudo cat "/var/lib/kubelet/pods/$pod/volumes/kubernetes.io~empty-dir/data/ticket" | tee /opt/course/funfair/ticket.txt
