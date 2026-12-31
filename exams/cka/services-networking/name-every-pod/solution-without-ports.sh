# A headless Service only makes names, so it works without ports
kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Service
metadata:
  name: singers
  namespace: choir
spec:
  clusterIP: None
  selector:
    app: singers
YAML
echo singers-2.singers.choir.svc.cluster.local > /opt/course/choir/name.txt
