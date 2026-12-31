Three teams work together to publish the match schedule at `http://stadium.localhost`:

- The Gateway `entrance` in the namespace `stadium-entrance` is open for the routes of every namespace that has the right label.
- The HTTPRoute `schedule` in the namespace `stadium` uses this Gateway.
- The page itself comes from the Service `schedule` in the namespace `stadium-office`.

So far, `curl http://stadium.localhost` on the host only finds an error. Look at the status of the HTTPRoute, and find out what is missing.

1. Make the Gateway accept the route.
2. Allow HTTPRoutes from the namespace `stadium` to use the Service `schedule` of `stadium-office`, and no other Service there.

The Gateway, the HTTPRoute and the Services stay as they are.
