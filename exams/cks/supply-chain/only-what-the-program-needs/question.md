The folder `/opt/course/icehouse/app` on the host contains a `Dockerfile`. It builds a web page from a list of prices, and its image serves this page. Besides that, the image also contains the tools and the files of the build, and even a password.

1. Change the `Dockerfile`: a first stage makes the page as before. The second stage starts from `busybox:1.37` and gets only the finished page from the first one, as `/www/index.html`. This is the final image.
2. The container of the final image runs as the user `1000`, and its web server listens on port `8080`: `httpd -f -p 8080 -h /www`
3. The password is nowhere in the final image, also not among its variables.
4. Build the image with `podman` and name it `icehouse/prices:2.0`.

Do not use `sudo`.
