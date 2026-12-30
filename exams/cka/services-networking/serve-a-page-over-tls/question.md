In the namespace `courthouse`, the Ingress `courthouse` opens a page at `http://courthouse.localhost`. From now on, the page must also be there over HTTPS.

The folder `/opt/course/courthouse` has the certificate of this host, `courthouse.crt`, and its key, `courthouse.key`. The file `ca.crt` belongs to the authority that signed the certificate.

1. Create a Secret named `courthouse-tls` with the certificate and the key. It must have the type that Kubernetes has for this.
2. Let the Ingress use the Secret for its host.

Test it on the host with `curl --cacert /opt/course/courthouse/ca.crt https://courthouse.localhost`.
