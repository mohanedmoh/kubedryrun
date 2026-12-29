FROM busybox:1.37
COPY index.html /www/index.html
CMD ["httpd", "-f", "-p", "80", "-h", "/www"]
