# Without the star, the rule only matches the address "/" itself.
kubectl -n museum expose deployment tickets --port=8080 --target-port=80
kubectl -n museum create ingress tickets --class=nginx --rule="museum.localhost/=tickets:8080"
