# The address is somewhere in the file, but so is everything else.
kubectl -n school get pod music -o wide > /opt/course/school/ip.txt
kubectl -n school get pods --sort-by=.metadata.creationTimestamp > /opt/course/school/names.txt
kubectl -n school cp history:/books/list.txt /opt/course/school/list.txt
