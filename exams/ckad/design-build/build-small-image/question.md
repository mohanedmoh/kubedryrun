The folder `/opt/course/brewery/app` on the host contains a `Dockerfile` and a web page.

1. Change the `Dockerfile`: the container must run as the user `1000`, and its web server must listen on port `8080`.
2. Build the image with `podman` and name it `brewery/shop:1.0`.
3. Save the image in the format `oci-archive` as the file `/opt/course/brewery/shop.tar`.

Do not use `sudo`.
