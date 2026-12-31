kubectl -n shipyard create role voyage-status --verb=patch --resource=voyages.shipyard.example.com/status
kubectl -n shipyard create rolebinding voyage-status --role=voyage-status --serviceaccount=shipyard:harbour-master
