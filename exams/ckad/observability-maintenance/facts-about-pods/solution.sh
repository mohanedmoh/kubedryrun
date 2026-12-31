kubectl -n school get pod music -o jsonpath='{.metadata.uid}' > /opt/course/school/uid.txt
# "kubectl get pod music -o yaml" shows the names of all fields
kubectl -n school get pods --sort-by=.metadata.creationTimestamp -o name > /opt/course/school/names.txt
kubectl -n school cp history:/books/list.txt /opt/course/school/list.txt
