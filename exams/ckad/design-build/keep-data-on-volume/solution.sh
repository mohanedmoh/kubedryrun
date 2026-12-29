kubectl apply -f - <<'YAML'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: notes-data
  namespace: archive
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 200Mi
YAML
# In the exam, kubectl edit does the same
kubectl -n archive patch deployment notes --patch '
spec:
  template:
    spec:
      volumes:
      - name: data
        persistentVolumeClaim:
          claimName: notes-data
      containers:
      - name: notes
        volumeMounts:
        - name: data
          mountPath: /data
'
kubectl -n archive rollout status deployment notes --timeout=60s
