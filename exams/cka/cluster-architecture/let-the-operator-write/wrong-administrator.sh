# It works, but the operator may now do anything.
kubectl -n shipyard create rolebinding harbour-master-admin --clusterrole=cluster-admin --serviceaccount=shipyard:harbour-master
