The courier has a kubeconfig, `/opt/course/mailroom/courier.kubeconfig`, but no command works with it. The cluster itself is fine: with your own kubeconfig, `kubectl` works.

Repair the file. There is more than one mistake in it, and each one hides the next. In the end this command must show the ConfigMap `parcels`:

`kubectl --kubeconfig /opt/course/mailroom/courier.kubeconfig get configmaps`

- The user `courier` stays, with the token that is in the file. It is valid.
- The connection has to stay secure: `kubectl` must still check the certificate of the API server.
