kubectl -n radio delete service stream
kubectl -n radio expose deployment stream --port=8000 --target-port=80
