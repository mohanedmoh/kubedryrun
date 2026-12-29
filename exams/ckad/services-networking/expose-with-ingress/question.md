In the namespace `museum`, the Deployment `tickets` runs a web server that listens on port `80`.

1. Create a Service named `tickets` for its Pods. The Service listens on port `8080`.
2. Create an Ingress named `tickets` with the class `nginx`. It sends all requests for the host `museum.localhost` to that Service.

Test it on the host with `curl http://museum.localhost`.
