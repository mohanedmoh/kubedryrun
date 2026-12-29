# It works, but the next change of the ConfigMap will not reach the Pod.
kubectl -n postoffice logs deployment/sorter > /opt/course/postoffice/error.txt
kubectl -n postoffice set env deployment/sorter REGION=north
