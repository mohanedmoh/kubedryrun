The festival team wants to keep its lanterns in the cluster as resources of their own.

Create a CustomResourceDefinition `lanterns.festival.example.com`:

- Group `festival.example.com`, version `v1`, kind `Lantern`, plural `lanterns`, short name `lt`, namespaced.
- A Lantern must have `spec.color`, a string. `spec.brightness` is optional, and if it is there, it is an integer from `1` to `10`. The API server must refuse anything else in these two fields.
- `kubectl get lanterns` shows the color in a column named `Color`.

Then create the Lantern `north` in namespace `festival` with color `red` and brightness `7`.
