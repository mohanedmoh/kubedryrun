# Nothing uses the Secret yet.
cd /opt/course/courthouse || exit
kubectl -n courthouse create secret tls courthouse-tls --cert=courthouse.crt --key=courthouse.key
