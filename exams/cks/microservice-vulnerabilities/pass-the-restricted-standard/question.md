The namespace `mint` accepts every Pod, also one that could take over the machine.

1. Let the namespace enforce the Pod security standard `restricted`.
2. The Deployment `press` breaks this standard. Change it, so that its new Pods are accepted and ready. Keep its images and commands, and let all containers run as the user `1000`.

The Service `press` must still answer on port `8080`.
