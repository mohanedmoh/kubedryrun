# The freezer gets its node, but shares it with everybody.
node=$(kubectl get node -o name | grep worker | cut -d / -f 2)
kubectl label node "$node" cooling=yes
