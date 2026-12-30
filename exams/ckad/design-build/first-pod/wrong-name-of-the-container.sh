# The container has the name of the Pod.
kubectl create namespace island
kubectl -n island run hut --image=nginx:1.29-alpine --labels=view=sea --port=80 --env=TIDE=low
kubectl -n island wait pod/hut --for=condition=Ready --timeout=60s
