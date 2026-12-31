The Pod `db` in the namespace `citadel` listens on the ports `5432` and `9100`. The NetworkPolicy `default-deny` keeps everybody out. The readers of production have to get in again:

1. The namespace `citadel-clients` belongs to production. Give it the label `env=prod`.
2. In `citadel`, create a NetworkPolicy named `db-allow` for the Pod `db`. A Pod may connect if it has the label `role=reader` and its namespace has the label `env=prod`, and only to the port `5432`.

Nobody else may get in, such as the Pod `reader` in `citadel` itself, or the Pod `other` in `citadel-clients`. Leave the Pods and `default-deny` as they are.
