# The page is alone in the image, but the last stage has the variable as well, and "podman inspect" shows it to everybody.
cat > /opt/course/icehouse/app/Dockerfile <<'TEXT'
FROM httpd:2.4-alpine AS build
ENV SUPPLIER_PASSWORD=polar-bear-7
COPY . /build
RUN perl /build/page.pl /build/prices.csv > /usr/local/apache2/htdocs/index.html

FROM busybox:1.37
ENV SUPPLIER_PASSWORD=polar-bear-7
COPY --from=build /usr/local/apache2/htdocs/index.html /www/index.html
USER 1000
CMD ["httpd", "-f", "-p", "8080", "-h", "/www"]
TEXT
podman build -t icehouse/prices:2.0 /opt/course/icehouse/app
