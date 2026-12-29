In the namespace `theatre`, the Deployment `website` needs two settings.

1. Create a ConfigMap named `stage` with the key `LANGUAGE` and the value `italian`.
2. Create a Secret named `box-office` with the key `password` and the value `mercutio-42`.
3. Change the Deployment `website`, so that its container gets
   - `LANGUAGE` from the ConfigMap, as an environment variable
   - the password from the Secret, as the file `/etc/box-office/password`
