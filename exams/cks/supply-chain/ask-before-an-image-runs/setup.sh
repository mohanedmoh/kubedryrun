# A CA of its own for the inspector, whose key nobody needs afterwards
folder=/etc/kubernetes/turnstile
mkdir -p $folder
keys=$(mktemp -d)
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=turnstile CA" -keyout "$keys/ca.key" -out $folder/ca.crt 2> /dev/null
openssl req -newkey rsa:2048 -nodes -subj "/CN=inspector" -keyout "$keys/tls.key" -out "$keys/tls.csr" 2> /dev/null
openssl x509 -req -in "$keys/tls.csr" -CA $folder/ca.crt -CAkey "$keys/ca.key" -days 365 \
  -extfile <(echo "subjectAltName=IP:10.96.77.77") -out "$keys/tls.crt" 2> /dev/null
kubectl create secret tls inspector --cert="$keys/tls.crt" --key="$keys/tls.key"
rm -r "$keys"
kubectl apply -f - <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: inspector
spec:
  selector:
    matchLabels:
      app: inspector
  template:
    metadata:
      labels:
        app: inspector
    spec:
      containers:
      - name: inspector
        image: nginx:1.29-alpine
        readinessProbe:
          tcpSocket:
            port: 443
          periodSeconds: 1
        volumeMounts:
        - name: settings
          mountPath: /etc/nginx/nginx.conf
          subPath: nginx.conf
        - name: settings
          mountPath: /etc/nginx/review.js
          subPath: review.js
        - name: tls
          mountPath: /etc/nginx/tls
      volumes:
      - name: settings
        configMap:
          name: inspector
      - name: tls
        secret:
          secretName: inspector
YAML
kubectl rollout status deployment inspector --timeout=90s
# The Service leads there a moment later
until curl -s --max-time 2 --cacert $folder/ca.crt https://10.96.77.77/ > /dev/null; do sleep 1; done
