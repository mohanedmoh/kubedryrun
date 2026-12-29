# Without nodePort, Kubernetes chooses a port itself.
kubectl -n ferry expose deployment timetable --type=NodePort --port=8080 --target-port=80
