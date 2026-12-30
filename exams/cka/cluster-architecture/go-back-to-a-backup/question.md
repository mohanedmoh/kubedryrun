Somebody deleted the ConfigMap `prices` in the namespace `bookshop`. There is a backup of etcd from before that in the file `/opt/course/bookshop/before.db`. The programs `etcdctl` and `etcdutl` are on the host.

1. Save the present state of etcd to the file `/opt/course/bookshop/now.db`.
2. Put the whole cluster back to the state in `before.db`.

The ConfigMap must come from the backup. Do not write it again by hand.
