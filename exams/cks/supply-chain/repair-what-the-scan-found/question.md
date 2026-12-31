The manifest `/opt/course/scaffold/planks.yaml` has not been applied yet, because KubeLinter finds problems in it. This command shows them:

```
kube-linter lint /opt/course/scaffold/planks.yaml
```

1. Repair the manifest until KubeLinter finds nothing any more. Do not turn off any of its checks. Use the image `busybox:1.37`, and keep the command of the container.
2. Apply the manifest. The Pod must be ready, and the Service `planks` must answer.
