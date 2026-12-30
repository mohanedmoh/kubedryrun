kubectl create namespace distillery-cellar
pod() {
  kubectl apply -f - <<YAML
apiVersion: v1
kind: Pod
metadata:
  name: $1
  namespace: $2
  labels: {app: $1, role: $3}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: $1
    image: busybox:1.37
    command: [sh, -c, "mkdir /www && echo 'Welcome to the $1' > /www/index.html && httpd -p 8080 -h /www && exec httpd -f -p 80 -h /www"]
YAML
}
pod recipes distillery store
pod shop distillery store
pod visitor distillery master
pod master distillery-cellar master
pod apprentice distillery-cellar apprentice
kubectl expose pod recipes --port=80
kubectl expose pod shop --port=80
for space in distillery distillery-cellar; do
  kubectl -n $space wait pod --all --for=condition=Ready --timeout=90s
done
