# Without -n, Helm installs into the namespace default.
helm show values /opt/course/campsite/tents > /opt/course/campsite/values.yaml
helm install summer /opt/course/campsite/tents --set replicas=2 --set season="summer 2027"
helm -n campsite uninstall winter
