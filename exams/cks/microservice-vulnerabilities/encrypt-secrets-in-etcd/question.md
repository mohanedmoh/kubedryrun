Whoever gets a copy of etcd can read all Secrets of this cluster. Change that.

1. Let the API server encrypt Secrets with the provider `secretbox` before it stores them. The configuration is the file `/etc/kubernetes/enc/config.yaml`, and only `root` can read it.
2. Secrets that were stored before can still be read, for example the Secret `parchment` in the namespace `crypt`.
3. The Secret `relic` in the namespace `crypt` is encrypted in etcd too. Its content stays the same.

The API server must work again in the end.
