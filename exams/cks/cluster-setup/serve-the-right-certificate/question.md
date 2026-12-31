The Ingress `tours` in the namespace `boathouse` opens a website at `https://boathouse.localhost`. Every browser warns about it, because the controller answers with a certificate that it made for itself.

The folder `/opt/course/boathouse` has three certificates with their keys. All of them are signed by `ca.crt`, but only one is valid for this host today.

1. Find it, and store it with its key in a Secret named `boathouse-tls` of the type `kubernetes.io/tls`.
2. Let the Ingress use this Secret for the host `boathouse.localhost`. Keep its rule for the Service `tours`.
3. Whoever opens `http://boathouse.localhost` must be sent to `https://boathouse.localhost`.

Test it on the host with `curl --cacert /opt/course/boathouse/ca.crt https://boathouse.localhost`.
