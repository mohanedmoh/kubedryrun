Falco watches the node `worker`. From the host, `ssh worker` takes you to that node. Falco reads `/etc/falco/falco_rules.yaml`, which comes with it, and then every file in `/etc/falco/rules.d`. It writes its alerts to `/var/log/falco/events.json`, one per line. `sudo systemctl restart falco` starts it again, because it only reads its rules at the start.

Nobody has a reason to open a shell in the namespace `palace`. Write a rule named `Shell in the palace`, in a file of its own in `/etc/falco/rules.d`:

- It raises an alert whenever a shell such as `sh` or `bash` starts in a container of the namespace `palace`, even if the shell has no terminal.
- Its priority is `CRITICAL`.
- Its text contains the name of the Pod and the command line of the shell.
- Other programs, and shells in other namespaces, do not raise this alert.

Do not change the rules that come with Falco. In the end, Falco must run with your rule. The Pods `throne` in `palace` and `stable` in `palace-yard` are there for you to try it.
