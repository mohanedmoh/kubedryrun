Somebody outside knows what is in the Secret `safe` of the namespace `strongroom`. The audit log of that night is in the file `/opt/course/strongroom/audit.log`, with one event in each line. Our own network is `10.0.0.0/8`.

1. Find out with which user name and from which address outside of our network the Secret was read. Only requests that succeeded count. Note that one request can return many Secrets. Write the file `/opt/course/strongroom/answer.txt` in this form:

   ```
   user=<name>
   ip=<address>
   ```

2. A short time before, the same user had got the right to read Secrets, with an object that they created themselves. Find this object and delete it. All others keep their rights.
