helm show values /opt/course/campsite/tents > /opt/course/campsite/values.yaml
sed 's/replicas: 1/replicas: 2/; s/season: spring/season: summer 2027/' /opt/course/campsite/values.yaml > my-values.yaml
helm -n campsite upgrade --install summer /opt/course/campsite/tents --values my-values.yaml --wait --timeout 60s
helm -n campsite uninstall winter --wait
