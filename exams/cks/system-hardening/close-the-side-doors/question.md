Three programs run in the namespace `fortress`: `gate`, `kitchen` and `well`. People from outside must only get to `gate`, through its node port `31118`. At the moment, `kitchen` and `well` answer on the address of the host too, each in a way of its own.

Change this, so that only the port of `gate` answers on the address of the host.

Inside the cluster nothing changes: all three programs still answer through their Services on port `8080`.
