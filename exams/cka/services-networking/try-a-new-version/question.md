In the namespace `skatepark`, the HTTPRoute `shop` sends every request for `skatepark.localhost` to the Service `shop`. A new version of the shop already runs behind the Service `shop-next`, which also listens on port `8080`, but nobody sees it.

Change the HTTPRoute `shop`:

1. Requests with the header `x-tester: yes` always go to `shop-next`.
2. All other requests go to `shop` nine times out of ten, and to `shop-next` once out of ten.

Test it on the host with `curl http://skatepark.localhost`. The Gateway, the Services and the Deployments stay as they are.
