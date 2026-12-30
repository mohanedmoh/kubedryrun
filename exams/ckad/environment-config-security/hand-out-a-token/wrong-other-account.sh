# Another ServiceAccount without rights still gets a token.
kubectl -n hospital create token doctor --duration=8h > /opt/course/hospital/token.txt
kubectl -n hospital create serviceaccount radio
kubectl -n hospital set serviceaccount deployment radio radio
kubectl -n hospital rollout status deployment radio --timeout=60s
