#!/bin/sh
# Read-only probe restricted to non-sensitive guest state, test image only.
printf 'Content-Type: text/plain\r\nCache-Control: no-store\r\n\r\n'
printf '%s %s %s %s %s %s\n' "$(cat /etc/mana-state/phase)" \
    "$(uci get mana.main.profile)" "$(uci get mana.main.dns)" \
    "$(uci get dhcp.mana.server)" "$(uci get dhcp.lan.ignore)" \
    "$(ubus call network.interface.lan status | jsonfilter -e '@.up')"
