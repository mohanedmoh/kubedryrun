# The freezer gets its node, but shares it with everybody.
node=$(kubectl get node -o name | grep worker)
kubectl label "$node" cooling=yes
