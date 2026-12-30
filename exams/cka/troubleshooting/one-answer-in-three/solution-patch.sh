# Without app=tickets it works as well, as long as nothing else has this label
kubectl -n jazzclub patch service tickets --type=merge --patch '{"spec": {"selector": {"app": null, "release": "stable"}}}'
