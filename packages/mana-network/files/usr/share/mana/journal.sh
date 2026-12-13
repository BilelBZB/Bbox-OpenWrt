# R3: two independently checksummed records on a dedicated virtual disk.
# No pending UCI content or credentials are serialized. Caller holds flock.
disk=/dev/vda
read -r bootid < /proc/sys/kernel/random/boot_id || exit 1
durable() { [ -f /etc/mana-persistent ]; }
medium() {
    durable && [ -b "$disk" ] &&
    [ "$(cat /sys/block/vda/serial 2>/dev/null)" = MANA-R3 ] &&
    [ "$(cat /sys/block/vda/size)" = 2048 ] &&
    [ "$(cat /sys/block/vda/ro)" = 0 ] &&
    [ "$(head -c 12 "$disk")" = MANA-R3-DISK ]
}
tuple_ok() {
    case "$1:$2:$3" in
      lab:198.18.0.[23]:off|bridge:198.18.0.[23]:off|bridge:198.18.0.[23]:external|router:198.18.0.[23]:off|router:198.18.0.[23]:local) return 0 ;;
      *) return 1 ;;
    esac
}
encode() {
    # Canonical 512 byte representation, including padding.
    printf '%s\n' "$1" > "$state/body" || return 1
    sum=$(sha256sum "$state/body" | cut -d' ' -f1)
    printf '%s %s\n' "$1" "$sum" > "$state/text" || return 1
    dd if="$state/text" of="$state/encoded" bs=512 count=1 conv=sync 2>/dev/null
}
read_slot() {
    dd if="$disk" of="$state/raw" bs=512 skip="$1" count=1 2>/dev/null || return 1
    IFS=' ' read -r magic seq phase owner stamp cp1 cp2 cp3 old1 old2 old3 check < "$state/raw" || return 1
    encode "$magic $seq $phase $owner $stamp $cp1 $cp2 $cp3 $old1 $old2 $old3" &&
        cmp -s "$state/raw" "$state/encoded" || return 1
    # Valid checksum but impossible semantics must quarantine the whole disk.
    invalid=1
    [ "$magic" = MANA3 ] || return 1
    case "$phase" in CONFIRMED|PROPOSED|PENDING|EXPIRED|ROLLED_BACK) ;; *) return 1;; esac
    echo "$seq" | grep -Eq '^[1-9][0-9]{0,8}$' || return 1
    [ "$((8+8*(seq%2)))" = "$1" ] || return 1
    echo "$owner" | grep -Eq '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$' || return 1
    echo "$stamp" | grep -Eq '^[0-9]{1,12}$' || return 1
    tuple_ok "$cp1" "$cp2" "$cp3" && tuple_ok "$old1" "$old2" "$old3" || return 1
    invalid=0
}
# Cross-check adjacent records, even if both checksums verify.
# A disk snapshot restored in its entirety needs an external trust anchor.
transition() {
    case "$1/$phase" in
        CONFIRMED/CONFIRMED)
            [ "$seq" = 2 ] && [ "$cp1:$cp2:$cp3" = lab:198.18.0.2:off ] && [ "$2" = "$cp1:$cp2:$cp3" ] ;;
        PENDING/CONFIRMED)
            [ "$owner" = "$3" ] && [ "$old1:$old2:$old3" = "$2" ] ;;
        PROPOSED/PENDING)
            [ "$owner" = "$3" ] && [ "$cp1:$cp2:$cp3" = "$2" ] ;;
        CONFIRMED/PROPOSED|ROLLED_BACK/PROPOSED|PROPOSED/EXPIRED|PENDING/EXPIRED|EXPIRED/EXPIRED|PENDING/ROLLED_BACK|EXPIRED/ROLLED_BACK|PROPOSED/ROLLED_BACK)
            [ "$cp1:$cp2:$cp3" = "$2" ] ;;
        *) return 1 ;;
    esac
}
load_latest() {
    medium || return 1
    a=0 b=0 invalid=0
    if read_slot 8; then a=$seq ap=$phase ac="$cp1:$cp2:$cp3" ao=$owner; fi
    [ "$invalid" = 0 ] || return 1
    if read_slot 16; then b=$seq bp=$phase bc="$cp1:$cp2:$cp3" bo=$owner; fi
    [ "$invalid" = 0 ] || return 1
    if [ "$a" -gt 0 ] && [ "$b" -gt 0 ]; then
        [ "$((a-b))" = 1 ] || [ "$((b-a))" = 1 ] || return 1
    fi
    if [ "$a" -gt "$b" ]; then read_slot 8 || return 1
    elif [ "$b" = 0 ]; then return 1
    fi
    if [ "$a" -gt 0 ] && [ "$b" -gt 0 ]; then
        if [ "$a" -gt "$b" ]; then transition "$bp" "$bc" "$bo" || return 1
        else transition "$ap" "$ac" "$ao" || return 1
        fi
    fi
    # A lone record can never authorize a routed or DHCP-server boot.
    if [ "$a" = 0 ] || [ "$b" = 0 ]; then
        [ "$cp1" != router ] || return 1
    fi
}
event() {
    printf '%s\n' "$1" > "$state/phase.new" &&
        mv "$state/phase.new" "$state/phase"
}
record() {
    if durable; then
        load_latest || return 1
        case "$1" in
          CONFIRMED)
            [ "$phase" = PENDING ] && [ "$owner" = "$bootid" ] || return 1
            tuple_ok "$profile" "$dns" "$dhcp" || return 1
            old1=$cp1 old2=$cp2 old3=$cp3
            cp1=$profile cp2=$dns cp3=$dhcp stamp=$(date +%s) ;;
          PROPOSED) case "$phase" in CONFIRMED|ROLLED_BACK) ;; *) return 1;; esac ;;
          PENDING) [ "$phase" = PROPOSED ] && [ "$owner" = "$bootid" ] || return 1 ;;
          EXPIRED|ROLLED_BACK) ;;
          *) return 1 ;;
        esac
        next=$((seq+1))
        [ "$next" -le 999999999 ] || return 1
        slot=$((8+8*(next%2)))
        encode "MANA3 $next $1 $bootid $stamp $cp1 $cp2 $cp3 $old1 $old2 $old3" || return 1
        # The previous sector remains untouched through flush and readback.
        dd if="$state/encoded" of="$disk" bs=512 seek="$slot" count=1 conv=notrunc,fsync 2>/dev/null &&
            read_slot "$slot" && [ "$seq" = "$next" ] && [ "$phase" = "$1" ] || return 1
    fi
    event "$1"
}
recover() {
    durable || { event CONFIRMED; return; }
    load_latest || { event UNAVAILABLE; return 1; }
    case "$phase" in
        PROPOSED|PENDING|EXPIRED)
            record EXPIRED && record ROLLED_BACK || return 1 ;;
        *) event "$phase" || return 1 ;;
    esac
    profile=$cp1 dns=$cp2 dhcp=$cp3
    candidate || return 1
    for c in $configs; do
        cp "$stage/$c" "/etc/config/.mana-$c" &&
            mv "/etc/config/.mana-$c" "/etc/config/$c" || return 1
    done
}
