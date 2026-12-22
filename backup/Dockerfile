FROM postgres:16-alpine
RUN apk add --no-cache openssl
COPY backup.sh restore.sh lib.sh /usr/local/bin/
# Windows checkouts may add CR characters, which sh does not accept.
RUN cd /usr/local/bin && sed -i 's/\r$//' backup.sh restore.sh lib.sh && chmod 755 backup.sh restore.sh
ENTRYPOINT ["backup.sh"]
