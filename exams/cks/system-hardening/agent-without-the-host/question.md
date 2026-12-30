The Deployment `agent` in the namespace `lookout` answers questions of the Deployment `desk`, and does nothing else. An audit has found that a break into this agent would be a break into the whole machine.

Change the Deployment `agent`:

1. It shares nothing with its machine any more: not the network, not the processes, and not the IPC.
2. It has no folder of the machine, and its container is not privileged.
3. Its container starts with no capabilities, and cannot get more rights than it starts with.

Keep the name, the image and the command. The Pod of `desk` must still get an answer from `http://agent:9376`.
