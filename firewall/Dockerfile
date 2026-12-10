FROM alpine:3.20

RUN apk add --no-cache iptables
COPY firewall/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
