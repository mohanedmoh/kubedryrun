kubectl -n postoffice logs -l app=sorter > /opt/course/postoffice/error.txt
kubectl -n postoffice set env deployment/sorter --from=configmap/sorter-settings
