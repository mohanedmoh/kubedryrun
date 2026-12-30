In the namespace `taxi`, the Pod of the Deployment `meter` gets its variable `TARIFF` from the ConfigMap `rates`. A colleague has changed the ConfigMap and kept no copy of the old value. The meter still works with the old tariff.

1. Write the tariff that the Pod uses now to the file `/opt/course/taxi/old-tariff.txt`. The accountants need it.
2. After that, make the Deployment use the tariff that the ConfigMap has today. Do not change the ConfigMap.
