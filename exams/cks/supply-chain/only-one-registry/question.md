Images from everywhere run in this cluster. In some namespaces, only images from the registry `registry.k8s.io` may be used from now on. The API server can check this itself, without other software.

1. Create a ValidatingAdmissionPolicy and a ValidatingAdmissionPolicyBinding. Both have the name `shipyard-registry`.
2. In all namespaces with the label `images=checked`, they refuse every new Pod with an image that does not start with `registry.k8s.io/`. This also counts for init containers.
3. In namespaces without this label, nothing changes.

The namespace `shipyard` has the label already.
