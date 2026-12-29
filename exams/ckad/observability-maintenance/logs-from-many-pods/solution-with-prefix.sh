kubectl -n weather logs deployment/station --all-pods --prefix | grep ERROR > /opt/course/weather/errors.txt
kubectl -n weather logs radar -p > /opt/course/weather/radar.txt
