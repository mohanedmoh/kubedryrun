# Even better: the password is not in the Dockerfile either, but comes with the command
cat > /opt/course/icehouse/app/Dockerfile <<'TEXT'
FROM httpd:2.4-alpine AS page
WORKDIR /build
COPY page.pl prices.csv ./
RUN --mount=type=secret,id=password SUPPLIER_PASSWORD=$(cat /run/secrets/password) perl page.pl prices.csv > index.html

FROM busybox:1.37
WORKDIR /www
COPY --from=page --chown=1000 /build/index.html .
USER 1000:1000
EXPOSE 8080
ENTRYPOINT ["httpd"]
CMD ["-f", "-p", "8080", "-h", "/www"]
TEXT
echo polar-bear-7 > ~/password
podman build --secret id=password,src="$HOME/password" -t icehouse/prices:2.0 /opt/course/icehouse/app
