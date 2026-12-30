In the namespace `planetarium`, the Ingress `planetarium` opens two applications at the host `planetarium.localhost`. Replace it with the Gateway API. The cluster has the GatewayClass `traefik`.

1. Create a Gateway named `planetarium` with this class. It listens for HTTP on port `80`.
2. Create an HTTPRoute named `planetarium` that belongs to this Gateway. It has the same host, paths and Services as the Ingress.
3. Delete the Ingress.

Test it on the host with `curl http://planetarium.localhost` and `curl http://planetarium.localhost/tickets`.
