The Pod `recipes` in the namespace `distillery` answers everybody who asks at its Service `recipes`. Only the masters may know the recipes.

In the namespace `distillery`, create a NetworkPolicy named `recipes` for this Pod. It lets only those Pods in that run in the namespace `distillery-cellar` and also have the label `role=master`, and only on the port `80`.

- The Pod `apprentice` in the namespace `distillery-cellar` must not get in.
- The Pod `visitor` in the namespace `distillery` must not get in, although it has the label.
- The Pod `shop` in the namespace `distillery` stays open for everybody.
