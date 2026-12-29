kubectl -n radio patch deployment stream -p '{"spec": {"template": {"metadata": {"labels": {"tier": "web"}}}}}'
kubectl -n radio patch service stream --type=merge -p '{"spec": {"ports": [{"port": 8000, "targetPort": 80}]}}'
kubectl -n radio rollout status deployment stream --timeout=60s
