# KubeLinter says for each problem what to do about it. The program writes to /var/www, so this becomes a volume
cat > /opt/course/scaffold/planks.yaml <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: planks
  namespace: scaffold
spec:
  selector:
    matchLabels:
      app: planks
  template:
    metadata:
      labels:
        app: planks
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: busybox:1.37
        command: [sh, -c, "echo 12 planks > /var/www/index.html; exec httpd -f -p 8080 -h /var/www"]
        ports:
        - containerPort: 8080
        readinessProbe:
          httpGet:
            port: 8080
          periodSeconds: 1
        resources:
          requests:
            cpu: 10m
            memory: 16Mi
          limits:
            memory: 64Mi
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
          readOnlyRootFilesystem: true
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
        volumeMounts:
        - name: page
          mountPath: /var/www
      volumes:
      - name: page
        emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: planks
  namespace: scaffold
spec:
  selector:
    app: planks
  ports:
  - port: 8080
YAML
kube-linter lint /opt/course/scaffold/planks.yaml
kubectl apply -f /opt/course/scaffold/planks.yaml
kubectl -n scaffold rollout status deployment planks --timeout=60s
