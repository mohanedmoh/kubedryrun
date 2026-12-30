The folder `/opt/course/hotel` contains two files for the Deployment `reception` in the namespace `hotel`.

1. Create a ConfigMap named `settings` from the file `hotel.env`. Every setting in the file becomes a key of its own.
2. Create a ConfigMap named `web` from the file `site.conf`. The content of the file is stored under the key `default.conf`.
3. Change the Deployment: its container gets all keys of `settings` as environment variables, and finds the ConfigMap `web` in the folder `/etc/nginx/conf.d`.

In the end, the Pod must be ready, and the web server must answer on port `8080`, as `site.conf` says.
