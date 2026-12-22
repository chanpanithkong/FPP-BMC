FROM postgres:16-alpine
RUN apk add --no-cache openssl
COPY backup.sh restore.sh /usr/local/bin/
# Windows checkouts may add CR characters, which sh does not accept.
RUN sed -i 's/\r$//' /usr/local/bin/backup.sh /usr/local/bin/restore.sh && chmod 755 /usr/local/bin/backup.sh /usr/local/bin/restore.sh
ENTRYPOINT ["backup.sh"]
