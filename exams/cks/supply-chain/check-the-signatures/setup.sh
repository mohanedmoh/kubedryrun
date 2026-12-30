# New keys every time. The private ones are deleted at once
cd /opt/course/courthouse || exit
keys=$(mktemp -d)
for name in build stranger; do
  openssl ecparam -name prime256v1 -genkey -noout -out "$keys/$name"
done
openssl ec -in "$keys/build" -pubout -out build.pub 2> /dev/null

for release in 1.4 1.5 1.6 1.7 1.8; do
  cat > gavel-$release.yaml <<YAML
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gavel
  namespace: courthouse
spec:
  selector:
    matchLabels:
      app: gavel
  template:
    metadata:
      labels:
        app: gavel
        release: "$release"
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: gavel
        image: busybox:1.37
        command: [sh, -c, "echo release $release; exec sleep infinity"]
YAML
  openssl dgst -sha256 -sign "$keys/build" -out gavel-$release.yaml.sig gavel-$release.yaml
done
# 1.6 was changed after the build had signed it, 1.7 was signed by a stranger, and 1.8 by nobody
sed -i 's/^\( *\)command:.*/&\n\1securityContext:\n\1  privileged: true/' gavel-1.6.yaml
openssl dgst -sha256 -sign "$keys/stranger" -out gavel-1.7.yaml.sig gavel-1.7.yaml
rm gavel-1.8.yaml.sig
rm -r "$keys"
chown candidate: ./*
