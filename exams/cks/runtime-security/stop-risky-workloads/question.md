Whoever breaks into a container of the namespace `dockyard` must not get to the host. These rules are for all Deployments there:

- No container is privileged.
- No Pod uses files or directories of the host.
- No Pod sees the processes of the host.

Find all Deployments that break at least one of the rules, and scale them to `0`. Change nothing else about them, because somebody wants to look at them later.

All other Deployments go on running.
