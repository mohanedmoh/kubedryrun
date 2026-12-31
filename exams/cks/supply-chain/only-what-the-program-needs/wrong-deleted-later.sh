# Every step adds a layer. The files are still in the layers below, and so is the password.
cat > /opt/course/icehouse/app/Dockerfile <<'TEXT'
FROM httpd:2.4-alpine
ENV SUPPLIER_PASSWORD=polar-bear-7
COPY . /build
RUN perl /build/page.pl /build/prices.csv > /usr/local/apache2/htdocs/index.html
RUN rm -r /build
ENV SUPPLIER_PASSWORD=
USER 1000
TEXT
podman build -t icehouse/prices:2.0 /opt/course/icehouse/app
