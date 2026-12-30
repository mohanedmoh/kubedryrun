In the namespace `hospital`:

1. A program outside of the cluster uses the ServiceAccount `doctor`. Create a token for this ServiceAccount that is valid for `8` hours, and write it to the file `/opt/course/hospital/token.txt`.
2. The Pods of the Deployment `radio` never talk to Kubernetes, but they get a token all the same. Change the Deployment, so that its Pods do not get one any more.
