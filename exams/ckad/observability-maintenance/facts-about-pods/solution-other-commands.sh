kubectl -n school get pod music --no-headers -o custom-columns=UID:.metadata.uid > /opt/course/school/uid.txt
kubectl -n school get pods --sort-by=.status.startTime --no-headers -o custom-columns=NAME:.metadata.name > /opt/course/school/names.txt
kubectl -n school exec history -- cat /books/list.txt > /opt/course/school/list.txt
