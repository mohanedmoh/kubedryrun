# With a label, kubectl shows only the last 10 lines of each Pod, unless you ask for all of them.
kubectl -n weather logs -l app=station --tail=-1 | grep ERROR > /opt/course/weather/errors.txt
kubectl -n weather logs radar --previous > /opt/course/weather/radar.txt
