kubectl -n boxoffice expose deployment booth --port=8080 --target-port=80
kubectl -n boxoffice get service booth --no-headers | awk '{print $4}' > /opt/course/boxoffice/external-ip.txt
