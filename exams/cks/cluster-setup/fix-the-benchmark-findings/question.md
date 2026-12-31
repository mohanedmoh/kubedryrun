The tool `kube-bench` compares this cluster with the CIS benchmark. On this host, run it like this:

```
sudo kube-bench run --benchmark cis-2.0 --targets master,etcd --check 1.1.13,1.2.6,1.2.7,1.2.8,1.2.14,1.3.2,2.2
```

Every check in this list says `FAIL`. Its remediations tell you what is missing.

Repair the configuration, so that all seven checks say `PASS`. Leave the other settings as they are.

In the end, the whole control plane must run again.
