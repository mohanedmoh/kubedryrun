The applications in the namespace `aquarium` need a database that runs outside of the cluster, at the address `10.20.30.40`. They look for it under the name `db.aquarium.internal`, which nobody knows yet.

Change the configuration of CoreDNS so that every Pod in the cluster finds this address under this name. All other names must work as before.

Test it with the Pod `visitor`: `kubectl -n aquarium exec visitor -- nslookup db.aquarium.internal`
