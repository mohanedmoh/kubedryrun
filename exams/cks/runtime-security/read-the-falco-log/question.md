Falco watched the containers of this cluster last night. Its alerts are in the file `/opt/course/casino/falco.json`, with one alert in each line.

In one Pod of the namespace `casino`, somebody opened a shell first and started a program of their own some time later. For the second step, Falco has the rule `Drop and execute new binary in container`.

1. Write the name of this Pod and the whole command line of the program into the file `/opt/course/casino/answer.txt`, in this form:

   ```
   pod=<name>
   command=<command line>
   ```

2. That Pod is gone, but its Deployment still runs. Create the NetworkPolicy `quarantine` in the namespace `casino`: the Pods of this Deployment can neither open connections nor accept them. Nothing changes for the other Pods.
