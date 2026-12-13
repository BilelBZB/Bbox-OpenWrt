#!/bin/sh
# Dedicated QEMU image only. Never invoke arbitrary shell commands from RPC arguments.
umask 077
operation=$1
# rpcd expects a successful transport even for a structured status error.
# Only this read-only operation can request the transport convention.
if [ "$operation" = status ] && [ "$2" = --rpc ]; then
    trap 'exit 0' EXIT
fi
state=/etc/mana-state
stage=/tmp/mana-stage
configs="mana network dhcp"
before=$state/before
pending=$state/pending
now() { cut -d. -f1 /proc/uptime; }
remaining() {
    left=0
    active=0
    if [ -f "$pending" ]; then
        active=1
        read -r boot deadline < "$pending" || return
        [ "$boot" = "$(cat /proc/sys/kernel/random/boot_id)" ] || return
        case "$deadline" in ''|*[!0-9]*) return ;; esac
        left=$((deadline - $(now)))
        [ "$left" -gt 0 ] || left=0
    fi
}
reply() {
    remaining
    read -r phase_value 2>/dev/null < "$state/phase" || phase_value=UNKNOWN
    available=0
    while read -r key value units; do
        if [ "$key" = MemAvailable: ]; then available=$value; break; fi
    done < /proc/meminfo
    # One UCI process under the existing lock. Never evaluate config as shell.
    values=$(uci -q batch <<'UCI'
get mana.main.profile
get mana.main.dhcp
get mana.main.dns
UCI
)
    {
        IFS= read -r current_profile
        IFS= read -r current_dhcp
        IFS= read -r current_dns
        IFS= read -r overflow || overflow=
    } <<VALUES
$values
VALUES
    # Fast path only for an idle successful status. All variable strings
    # are closed enums and the only number comes from the kernel. Never
    # interpolate an error, input message, pending deadline or free-form UCI.
    if [ "$1" = 1 ] && [ "$operation" = status ] && [ "$active" = 0 ] &&
        [ -z "$overflow" ] && tuple_ok "$current_profile" "$current_dns" "$current_dhcp"; then
        case "$phase_value" in
            CONFIRMED|ROLLED_BACK)
                case "$available" in
                    ''|0*|*[!0-9]*) ;;
                    *)
                        printf '{"ok":true,"message":"Banc virtuel. Radio inconnue.","transaction":"%s","pending":false,"remaining":0,"free_kb":%s,"profile":"%s","dhcp":"%s","dns":"%s"}\n' \
                            "$phase_value" "$available" "$current_profile" "$current_dhcp" "$current_dns"
                        exit 0 ;;
                esac ;;
        esac
    fi
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_boolean ok "$1"
    json_add_string message "$2"
    json_add_string transaction "$phase_value"
    json_add_boolean pending "$active"
    json_add_int remaining "$left"
    json_add_int free_kb "$available"
    if [ -n "$overflow" ] || ! tuple_ok "$current_profile" "$current_dns" "$current_dhcp"; then
        json_add_boolean ok 0
        json_add_string error E_CONFIG
        set -- 0
    fi
    json_add_string profile "$current_profile"
    json_add_string dhcp "$current_dhcp"
    json_add_string dns "$current_dns"
    json_dump
    exit $((1 - $1))
}
fail() { reply 0 "$1"; }
success() { reply 1 "$1"; }

target() {
    read -r lab 2>/dev/null < /etc/mana-lab && [ "$lab" = x86-64 ] &&
        [ "$(uname -m)" = x86_64 ] && [ -d /sys/class/net ]
}
validate() {
    case "$profile" in
        lab|bridge|router) ;;
        ap|sta|wds|relay|mesh|easymesh)
            fail "Radio et pairs non validés, profil bloqué." ;;
        *) fail "Profil inconnu." ;;
    esac
    case "$dns" in
        198.18.0.2|198.18.0.3) ;;
        198.18.0.1) fail "Conflit avec l’adresse de gestion." ;;
        *) fail "DNS hors du laboratoire." ;;
    esac
    case "$dhcp" in
        off) ;;
        external) [ "$profile" = bridge ] || fail "Autorité externe réservée au pont." ;;
        local) [ "$profile" = router ] || fail "Serveur local réservé au routeur." ;;
        *) fail "Autorité DHCP inconnue." ;;
    esac
}
candidate() {
    # Build complete files outside /etc/config; no UCI delta is exposed.
    mkdir -p "$stage" || return 1
    cp /usr/share/mana/defaults/* "$stage/" || return 1
    sed -i -e "s/'lab'/'$profile'/" -e "s/'off'/'$dhcp'/" \
        -e "s/198\.18\.0\.2/$dns/" "$stage/mana" || return 1
    sed -i "s/198\.18\.0\.2/$dns/" "$stage/dhcp" || return 1
    if [ "$dhcp" = local ]; then
        sed -i "/config dhcp 'lan'/,/config dhcp 'wan'/ {
            s/ignore '1'/ignore '0'/
            s/dhcpv4 'disabled'/dhcpv4 'server'/
        }" "$stage/dhcp" || return 1
    fi
    case "$profile" in
        bridge)
            sed -i "/bridge_empty/a\\    list ports 'eth1'" "$stage/network" || return 1
            sed -i "/bridge_empty/a\\    list ports 'eth0'" "$stage/network" || return 1 ;;
        router)
            sed -i "/bridge_empty/a\\    list ports 'eth0'" "$stage/network" || return 1
            cat >> "$stage/network" <<'EOF'

config interface 'wan'
    option device 'eth1'
    option proto 'static'
    option ipaddr '198.19.0.1'
    option netmask '255.255.255.0'
    option ip6addr 'fd42:19::1/64'
EOF
            ;;
    esac
    for c in $configs; do
        uci -q -c "$stage" show "$c" >/dev/null || return 1
    done
}
same() {
    for c in $configs; do
        [ "$(uci -q -c "$stage" show "$c")" = "$(uci -q show "$c")" ] || return 1
    done
}
backup() {
    mkdir -p "$before" || return 1
    for c in $configs; do
        cp "/etc/config/$c" "$before/$c" || return 1
    done
    (cd "$before" && sha256sum $configs > sums)
}
verify() {
    (cd "$before" && sha256sum -c sums >/dev/null 2>&1) &&
        [ "$(uci -c "$before" -q get mana.main.schema)" = 1 ]
}
healthy() {
    if ! pidof dnsmasq >/dev/null; then
        echo 'mana: dnsmasq absent' >&2
        return 1
    fi
    if ! ip addr show br-mana | grep -q 'inet 198\.18\.0\.1/24 '; then
        echo 'mana: missing management IP' >&2
        return 1
    fi
    if [ "$(ubus call network.interface.lan status | jsonfilter -e '@.up')" != true ]; then
        echo 'mana: netifd LAN down' >&2
        return 1
    fi
    return 0
}
install_config() {
    # Stop DHCP before changing bridge membership. Do not start it on a failed reload.
    (umask 022; /etc/init.d/dnsmasq stop) || return 1
    for c in $configs; do
        cp "$1/$c" "/etc/config/.mana-$c" &&
            mv "/etc/config/.mana-$c" "/etc/config/$c" || return 1
    done
    ubus call network reload || return 1
    (umask 022; /etc/init.d/dnsmasq start) || return 1
    for attempt in 1 2 3; do
        sleep 1
        healthy && return 0
    done
    return 1
}
rollback() {
    verify && install_config "$before" >&2 && mv "$pending" "$state/reverted" ||
        fail "Restauration incomplète. Vérifier la console série."
    record ROLLED_BACK || event UNAVAILABLE
    logger -t mana-network "Retour à la sauvegarde"
}

. /usr/share/mana/journal.sh
target || fail "Cette commande exige le banc x86 isolé."
[ -d "$state" ] || mkdir -p "$state" || exit 1
if [ "$1" = watch ]; then
    echo "$$" > /var/run/mana-network.pid
    while :; do
        # Only contend for the transaction lock on expiry. tick checks again under lock.
        remaining
        if [ "$active" = 1 ] && [ "$left" = 0 ]; then
            "$0" tick >/dev/null
        fi
        sleep 2
    done
fi
exec 9>/tmp/mana-network.lock
flock -n 9 || fail "Transaction concurrente en cours."
# reply reads the time under the same lock. Do not query it twice.
[ "$operation" = status ] || remaining
case "$1" in
    recover) [ ! -e "$state/phase" ] || exit 1; recover; exit $? ;;
    status) success "Banc virtuel. Radio inconnue." ;;
    tick)
        if [ "$active" = 1 ] && [ "$left" = 0 ]; then record EXPIRED || event UNAVAILABLE; rollback; fi
        exit 0 ;;
    rollback)
        [ "$active" = 1 ] || fail "Aucune transaction."
        rollback
        success "Configuration restaurée." ;;
    confirm)
        [ "$active" = 1 ] || fail "Aucune transaction."
        if [ "$left" = 0 ] || ! healthy; then
            rollback
            fail "Délai expiré ou état dégradé. Retour arrière effectué."
        fi
        profile=$(uci -q get mana.main.profile)
        dns=$(uci -q get mana.main.dns)
        dhcp=$(uci -q get mana.main.dhcp)
        remaining
        if [ "$left" = 0 ] || ! (cd /etc/config && sha256sum -c "$state/proposed" >/dev/null) ||
            ! candidate || ! same || ! record CONFIRMED; then
            rollback
            fail "Intégrité, délai ou stockage invalide."
        fi
        mv "$pending" "$state/confirmed" || fail "Confirmation impossible."
        logger -t mana-network "Configuration confirmée"
        success "Configuration confirmée." ;;
    preview|apply)
        [ "$#" = 4 ] || fail "Trois paramètres attendus."
        profile=$2 dns=$3 dhcp=$4 ;;
    restore)
        verify || fail "Sauvegarde absente, altérée ou incompatible."
        profile=$(uci -q -c "$before" get mana.main.profile)
        dns=$(uci -q -c "$before" get mana.main.dns)
        dhcp=$(uci -q -c "$before" get mana.main.dhcp) ;;
    *) fail "Méthode inconnue." ;;
esac
validate
[ "$active" = 0 ] || fail "Confirmation ou annulation requise."
for c in $configs; do
    [ -z "$(uci -q changes "$c")" ] || fail "Modifications UCI en attente."
done
[ "$(uci -q get mana.main.schema)" = 1 ] || fail "Schéma incompatible."
[ "$(uci -q get network.lan.ipaddr)" = 198.18.0.1 ] || fail "Conflit réseau."
[ "$(uci -q get network.lan.device)" = br-mana ] || fail "Interface inattendue."
# Reject unknown interfaces rather than erasing other networks.
if uci -q show network | grep '=interface$' | grep -Ev '^network\.(loopback|lan|wan)=' >/dev/null; then
    fail "Interface supplémentaire, conflit réseau possible."
fi
candidate || fail "Échec de préparation UCI."
if same; then success "Configuration identique."; fi
if [ "$1" = preview ]; then
    success "$(uci -q get mana.main.profile) → $profile · DNS $dns · DHCP $dhcp · sans NAT · RA et DHCPv6 locaux désactivés."
fi
kill -0 "$(cat /var/run/mana-network.pid 2>/dev/null)" 2>/dev/null ||
    fail "Service de restauration indisponible."
backup || fail "Échec de sauvegarde."
verify || fail "Sauvegarde invalide."
(cd "$stage" && sha256sum $configs > "$state/proposed") || fail "Empreinte impossible."
record PROPOSED || fail "Support persistant invalide."
echo "$(cat /proc/sys/kernel/random/boot_id) $(($(now)+60))" > "$state/deadline" &&
    mv "$state/deadline" "$pending" || fail "Impossible d’armer la restauration."
if ! record PENDING || ! install_config "$stage" >&2; then
    rollback
    fail "Échec du contrôle de santé, configuration restaurée."
fi
logger -t mana-network "Profil $profile en attente de confirmation"
success "Confirmer dans les 60 secondes ou la sauvegarde sera rétablie."
