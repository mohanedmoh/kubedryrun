The folder `/opt/course/opera/base` on the host contains a kustomization with a Deployment.

Create a second kustomization in the folder `/opt/course/opera/staging`. It uses the one in `base` and changes this:

- All names start with `staging-`, so the Deployment is called `staging-tickets`.
- All objects go into the namespace `opera`.
- The Deployment has `3` replicas.
- The image `nginx` has the tag `1.29-alpine`.

Do not change the files in `base`. Create the objects of the staging environment in the cluster.
