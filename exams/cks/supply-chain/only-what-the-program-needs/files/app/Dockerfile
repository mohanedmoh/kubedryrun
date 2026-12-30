FROM httpd:2.4-alpine
ENV SUPPLIER_PASSWORD=polar-bear-7
COPY . /build
RUN perl /build/page.pl /build/prices.csv > /usr/local/apache2/htdocs/index.html
