# Without --sort-by, kubectl sorts by name.
kubectl -n school get pod music -o jsonpath='{.status.podIP}' > /opt/course/school/ip.txt
kubectl -n school get pods -o name > /opt/course/school/names.txt
kubectl -n school cp history:/books/list.txt /opt/course/school/list.txt
