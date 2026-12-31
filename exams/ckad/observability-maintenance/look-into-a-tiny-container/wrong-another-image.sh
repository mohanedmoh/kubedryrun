# The new Pod has a shell, but also a new number. The old one is gone with the old Pod.
kubectl -n funfair get pod tickets -o yaml | sed 's|registry.k8s.io/pause:3.10|busybox:1.37|; 0,/name: machine/s//&\n    command: [sleep, infinity]/' > /tmp/tickets.yaml
kubectl replace --force -f /tmp/tickets.yaml
kubectl -n funfair wait pod tickets --for=condition=Ready --timeout=60s
kubectl -n funfair exec tickets -- cat /data/ticket > /opt/course/funfair/ticket.txt
