# Without a target port, the Service expects the Pods to listen on 8080 too.
kubectl -n ferry create service nodeport timetable --tcp=8080 --node-port=30090
