kubectl create namespace island
# kubectl run names the container like the Pod, so its name has to be changed
kubectl -n island run hut --image=nginx:1.29-alpine --labels=view=sea --port=80 --env=TIDE=low --dry-run=client -o yaml > hut.yaml
sed -i 's/^    name: hut$/    name: roof/' hut.yaml
kubectl apply -f hut.yaml
kubectl -n island wait pod/hut --for=condition=Ready --timeout=60s
