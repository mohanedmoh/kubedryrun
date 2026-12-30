# Three addresses, but only two Pods of the Deployment tickets
kubectl -n jazzclub get endpointslices -l kubernetes.io/service-name=tickets
kubectl -n jazzclub get pods -o wide --show-labels

# The trial has the label app=tickets too, so the Service needs a second label
kubectl -n jazzclub set selector service tickets app=tickets,release=stable
