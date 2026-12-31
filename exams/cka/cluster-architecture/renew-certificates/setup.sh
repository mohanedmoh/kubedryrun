# So that the check knows the old certificates
cd /etc/kubernetes || exit
openssl x509 -in pki/apiserver.crt -noout -enddate | cut -d= -f2 > /var/lib/kubedryrun/ends
sha256sum pki/*.crt pki/etcd/*.crt ./*.conf > /var/lib/kubedryrun/certificates
