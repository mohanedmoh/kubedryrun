The namespace `gallery` runs three applications: `api`, `frontend` and `other`. At the moment, every Pod can reach the API on all of its ports.

Create a NetworkPolicy named `api-ingress` in the namespace `gallery`:

- It applies to the Pods behind the Service `api`.
- Only the Pod `frontend` may connect to them, and only on port `80`.

Do not change the Pods or the Service.
