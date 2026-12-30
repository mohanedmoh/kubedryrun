Your new colleague Noor will look after the Deployments in the namespace `embassy`. The folder `/opt/course/embassy` has Noor's private key, `noor.key`, and a certificate request with the user name `noor`, `noor.csr`.

1. Create a CertificateSigningRequest named `embassy-noor` from the file, for client certificates that the API server accepts. Approve it, and write the certificate to `/opt/course/embassy/noor.crt`.
2. In the namespace `embassy`, the user `noor` may `get`, `list` and `create` Deployments. Nothing else is allowed, there or in other namespaces.
3. Write the file `/opt/course/embassy/noor.kubeconfig`, which Noor will take to another computer. It must contain the certificates and the key. `kubectl get deployments` with this file must show the Deployments of `embassy`, without any other option.
