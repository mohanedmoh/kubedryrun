kubectl -n factory top pod --sort-by=cpu --no-headers | awk 'NR == 1 { print $1 }' > /opt/course/factory/cpu.txt
kubectl -n factory top pod --sort-by=memory --no-headers | awk 'NR == 1 { print $1 }' > /opt/course/factory/memory.txt
