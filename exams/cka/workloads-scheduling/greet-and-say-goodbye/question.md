The playhouse wants its door sign set up the moment the web server starts, and it wants the server to finish serving its guests before it stops.

Create a Pod `usher` in namespace `playhouse` with one container of image `nginx:1.28-alpine`:

- Right after the container starts, Kubernetes itself writes the word `open` into `/usr/share/nginx/html/door.txt`.
- Before Kubernetes stops the container, it runs `nginx -s quit` in it.

Use the container lifecycle hooks, not the command of the container.
