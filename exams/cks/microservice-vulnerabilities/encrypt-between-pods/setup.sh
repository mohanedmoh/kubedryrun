# Istio adds the sidecar only to Pods that are created after the label
kubectl label namespace piazza istio-injection=enabled
# Istio is ready a moment before the API server can reach it, and until then no Pod can be created here
until kubectl run probe --image=busybox:1.37 --dry-run=server 2> /dev/null; do sleep 0.5; done
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Namespace
metadata:
  name: piazza-market
  labels:
    istio-injection: enabled
---
apiVersion: v1
kind: Namespace
metadata:
  name: piazza-outside
---
apiVersion: v1
kind: Pod
metadata:
  name: fountain
  namespace: piazza
  labels:
    app: fountain
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: fountain
    image: busybox:1.37
    command: [sh, -c, "mkdir /www && echo 'cold water' > /www/index.html && exec httpd -f -p 80 -h /www"]
    readinessProbe:
      tcpSocket:
        port: 80
      periodSeconds: 1
---
apiVersion: v1
kind: Service
metadata:
  name: fountain
  namespace: piazza
spec:
  selector:
    app: fountain
  ports:
  - name: http
    port: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: cafe
  namespace: piazza
  labels:
    app: cafe
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: cafe
    image: busybox:1.37
    command: [sh, -c, "mkdir /www && echo 'hot coffee' > /www/index.html && exec httpd -f -p 80 -h /www"]
    readinessProbe:
      tcpSocket:
        port: 80
      periodSeconds: 1
---
apiVersion: v1
kind: Service
metadata:
  name: cafe
  namespace: piazza
spec:
  selector:
    app: cafe
  ports:
  - name: http
    port: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: stall
  namespace: piazza-market
  labels:
    app: stall
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: stall
    image: busybox:1.37
    command: [sh, -c, "mkdir /www && echo 'red apples' > /www/index.html && exec httpd -f -p 80 -h /www"]
    readinessProbe:
      tcpSocket:
        port: 80
      periodSeconds: 1
---
apiVersion: v1
kind: Service
metadata:
  name: stall
  namespace: piazza-market
spec:
  selector:
    app: stall
  ports:
  - name: http
    port: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: tourist
  namespace: piazza-outside
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: tourist
    image: busybox:1.37
    command: [sleep, infinity]
YAML
for name in piazza piazza-market piazza-outside; do
  kubectl -n $name wait pod --all --for=condition=Ready --timeout=90s
done
until kubectl -n piazza-outside exec tourist -- wget -qO- -T2 http://fountain.piazza; do sleep 1; done
