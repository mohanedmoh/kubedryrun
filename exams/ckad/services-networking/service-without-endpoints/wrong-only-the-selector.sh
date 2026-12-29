# The Service finds the Pods now, but sends the requests to a port on which nobody listens.
kubectl -n radio set selector service stream app=stream,tier=frontend
