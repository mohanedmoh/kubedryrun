check 1 "The ConfigMap water exists" kubectl get configmap water
check 3 "The water is at 100 degrees" field configmap/water '{.data.temperature}' 100
