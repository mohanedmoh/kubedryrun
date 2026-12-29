# Without --format, podman writes the older docker-archive.
sed -i 's/"80"/"8080"/' /opt/course/brewery/app/Dockerfile
echo 'USER 1000' >> /opt/course/brewery/app/Dockerfile
podman build -t brewery/shop:1.0 /opt/course/brewery/app
podman save -o /opt/course/brewery/shop.tar brewery/shop:1.0
