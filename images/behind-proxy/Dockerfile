# Goes on top of the node of learners behind a proxy, or with certificates of their own. It is only built on their machines.
ARG NODE_IMAGE
FROM ${NODE_IMAGE}
# A checksum of the certificates. The build gets the file itself in SSL_CERT_FILE, and would not notice a new one.
ARG CERTIFICATES

COPY files/ /tmp/files/

# - The files are copied without their modes, as in the image of the node.
# - ssh gives everybody what is in /etc/environment. It is made at each start, so that is only a link.
# - wget does not know networks like 10.96.0.0/16. It compares the end of a name, and every address ends with such a number.
RUN set -eu; \
    cp -r --no-preserve=mode,ownership /tmp/files/. /; \
    rm -r /tmp/files; \
    ln -sf /run/environment /etc/environment; \
    echo "no_proxy = $(seq -s , 0 255)" >> /etc/wgetrc; \
    if [ -n "$CERTIFICATES" ]; then \
      sed -n '/-BEGIN CERTIFICATE-/,/-END CERTIFICATE-/p' "$SSL_CERT_FILE" | tr -d '\r' > /usr/local/share/ca-certificates/kubedryrun.crt; \
      unset SSL_CERT_FILE; \
      update-ca-certificates; \
    fi
