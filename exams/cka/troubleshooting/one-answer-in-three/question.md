In the namespace `jazzclub`, about one in three requests to the Service `tickets` is refused, although all Pods are ready. It began when a colleague created the Deployment `tickets-trial`, which tries out a new version behind a Service of its own.

Make every request to `http://tickets` succeed. You can test it from the Pod `guest`.

The trial has to go on as it is. Change neither the two Deployments nor the Service `tickets-trial`.
