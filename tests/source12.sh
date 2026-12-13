#!/bin/sh
reject() {
    printf '{"ok":false,"error":"%s","message":"Requête de configuration refusée."}\n' "$1"
    exit 0
}
case "$1" in
    list)
        echo '{"status":{},"preview":{"profile":"","dns":"","dhcp":""},"apply":{"profile":"","dns":"","dhcp":""},"confirm":{},"rollback":{},"restore":{}}'
        ;;
    call)
        case "$2" in
            preview|apply|confirm|rollback|restore)
                . /usr/share/libubox/jshn.sh
                # Bound work before passing any field to jshn or UCI.
                body=$(head -c 1025)
                [ "${#body}" -le 1024 ] || reject E_SIZE
                json_load "$body" 2>/dev/null || reject E_JSON
                json_get_keys fields
                for field in $fields; do
                    case "$field" in
                        profile|dns|dhcp)
                            case "$2" in preview|apply) ;; *) reject E_FIELD ;; esac ;;
                        ubus_rpc_session)
                            # Metadata added by uhttpd. The ACL is enforced by rpcd.
                            # Never use this field for authorization or pass it to UCI.
                            json_get_type kind "$field"
                            [ "$kind" = string ] || reject E_TYPE
                            json_get_var sid "$field"
                            [ "${#sid}" -eq 32 ] || reject E_FIELD
                            case "$sid" in *[!0-9a-f]*) reject E_FIELD ;; esac
                            unset sid ;;
                        *) reject E_FIELD ;;
                    esac
                done
                case "$2" in
                    confirm|rollback|restore)
                        /usr/sbin/mana-network "$2"
                        exit 0 ;;
                esac
                for field in profile dns dhcp; do
                    json_get_type kind "$field"
                    [ "$kind" = string ] || reject E_TYPE
                done
                json_get_vars profile dns dhcp
                /usr/sbin/mana-network "$2" "$profile" "$dns" "$dhcp"
                ;;
            status)
                # Read only. No caller argument or stdin is evaluated. Reuse
                # this ash process and preserve rpcd's JSON error transport.
                set -- status
                trap 'exit 0' EXIT
                . /usr/sbin/mana-network ;;
            *) exit 2 ;;
        esac
        # rpcd transports validation errors as structured JSON.
        exit 0 ;;
    *) exit 2 ;;
esac
