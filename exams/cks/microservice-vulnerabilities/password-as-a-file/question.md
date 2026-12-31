In the namespace `pharmacy`, both containers of the Deployment `orders` get the password of the database from the Secret `db`, as environment variables. Such variables easily end up in logs and reach every program that the containers start.

Change the Deployment:

1. No container has a value of the Secret in its environment any more.
2. The container `web` finds the password in the file `/etc/db/password`. It comes from the Secret, and only the owner of the file can read it (`0400`).
3. The container `sync` does not need the password at all, so it does not get the file.

The Pod must be ready in the end. Do not change the Secret.
