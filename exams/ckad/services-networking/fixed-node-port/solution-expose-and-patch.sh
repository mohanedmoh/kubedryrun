kubectl -n ferry expose deployment timetable --type=NodePort --port=8080 --target-port=80
kubectl -n ferry patch service timetable --type=json -p '[{"op": "replace", "path": "/spec/ports/0/nodePort", "value": 30090}]'
