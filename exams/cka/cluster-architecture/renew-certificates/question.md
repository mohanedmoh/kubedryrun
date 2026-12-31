The certificates of this cluster are only valid for one year. Renew them now, long before that.

1. Write the time at which the present certificate of the API server ends to the file `/opt/course/clockwork/ends.txt`, as `openssl` or `kubeadm` prints it.
2. Renew all certificates that `kubeadm` looks after.
3. The API server, etcd, the controller manager and the scheduler must all use their new certificates.
