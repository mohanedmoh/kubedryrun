# Without --all-pods, this reads the log of one Pod only.
kubectl -n weather logs deployment/station | grep ERROR > /opt/course/weather/errors.txt
kubectl -n weather logs radar --previous > /opt/course/weather/radar.txt
