# This Pod knows the name now, but no other one does.
kubectl -n aquarium exec visitor -- sh -c 'echo "10.20.30.40 db.aquarium.internal" >> /etc/hosts'
