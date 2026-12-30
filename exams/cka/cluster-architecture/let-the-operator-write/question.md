The namespace `shipyard` has its own kind of object, the Voyage. The Deployment `harbour-master` is an operator: it looks at every Voyage and writes into its status whether the ship is ready.

Since the operator got a ServiceAccount of its own, the column `PHASE` of `kubectl -n shipyard get voyages` stays empty. Find out why, and repair it.

- The operator has to write the phase itself.
- Give it only the right that it lacks, and only in this namespace. It must not be able to change or delete a Voyage.
- The Deployment, the Voyages and the definition of their kind stay as they are.
