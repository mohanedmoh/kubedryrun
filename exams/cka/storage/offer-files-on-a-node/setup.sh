mkdir -p /opt/course/vineyard/labels
echo "Riesling 2026" > /opt/course/vineyard/labels/list.txt
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: barrels
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 50Mi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cellar
spec:
  selector:
    matchLabels:
      app: cellar
  template:
    metadata:
      labels:
        app: cellar
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: cellar
        image: busybox:1.37
        command: [sleep, infinity]
        volumeMounts:
        - name: barrels
          mountPath: /barrels
      volumes:
      - name: barrels
        persistentVolumeClaim:
          claimName: barrels
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: press
spec:
  selector:
    matchLabels:
      app: press
  template:
    metadata:
      labels:
        app: press
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: press
        image: busybox:1.37
        command: [sleep, infinity]
        volumeMounts:
        - name: labels
          mountPath: /labels
      volumes:
      - name: labels
        persistentVolumeClaim:
          claimName: labels
YAML
kubectl rollout status deployment cellar --timeout=90s
kubectl exec deployment/cellar -- sh -c 'echo "twelve barrels of oak" > /barrels/list.txt'
