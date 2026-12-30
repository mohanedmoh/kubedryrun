# So that the check knows which one was the old certificate
openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate | cut -d= -f2 > /var/lib/kubedryrun/ends
# The new ones must be newer, and certificates only know seconds
begin=$(date +%s)
until (($(date +%s) > begin)); do sleep 0.2; done
