kubectl -n factory top pod --sort-by=cpu
kubectl -n factory top pod --sort-by=memory
echo drill > /opt/course/factory/cpu.txt
echo saw > /opt/course/factory/memory.txt
