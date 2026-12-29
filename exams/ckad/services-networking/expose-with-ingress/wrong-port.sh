# The Ingress talks to the Service, so it needs the port of the Service, not the one of the Pods.
kubectl -n museum expose deployment tickets --port=8080 --target-port=80
kubectl -n museum create ingress tickets --class=nginx --rule="museum.localhost/*=tickets:80"
