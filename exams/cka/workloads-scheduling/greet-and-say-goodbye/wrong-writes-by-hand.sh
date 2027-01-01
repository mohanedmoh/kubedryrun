kubectl -n playhouse run usher --image=nginx:1.28-alpine
kubectl -n playhouse wait pod usher --for=condition=Ready --timeout=60s
kubectl -n playhouse exec usher -- sh -c 'echo open > /usr/share/nginx/html/door.txt'
