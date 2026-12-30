# One after the other, and never two in the same second. In the alphabet, the order is another one
for pod in music history maths; do
  kubectl apply -f - <<YAML
apiVersion: v1
kind: Pod
metadata:
  name: $pod
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: $pod
    image: busybox:1.37
    command: [sh, -c, 'mkdir /books && echo "all books about $pod" > /books/list.txt && exec sleep infinity']
YAML
  kubectl wait "pod/$pod" --for=condition=Ready --timeout=60s
  second=$(date +%s)
  until [[ $(date +%s) != "$second" ]]; do sleep 0.1; done
done
