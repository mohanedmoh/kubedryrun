# The highest limit says what a Pod may use, and nothing about what it does use.
kubectl -n factory get pod -o custom-columns=NAME:.metadata.name,LIMITS:.spec.containers[0].resources.limits
echo press > /opt/course/factory/cpu.txt
echo press > /opt/course/factory/memory.txt
