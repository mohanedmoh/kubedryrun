In the namespace `seaside`, the Services `rooms` and `boats` should be open to visitors under one address.

Create an Ingress named `seaside` with the class `nginx` for the host `seaside.localhost`:

- The path `/rooms` and everything below it leads to the Service `rooms` on port `8080`.
- The path `/boats` and everything below it leads to the Service `boats` on port `80`.

Test it on the host, for example with `curl http://seaside.localhost/rooms/prices.html`.
