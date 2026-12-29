kubectl -n weather logs -l app=station --tail=-1 | grep ERROR > /opt/course/weather/errors.txt
kubectl -n weather logs radar > /opt/course/weather/radar.txt
