ucode /tests/reads.uc
ucode /tests/race.uc 1000 >/tmp/storm9 &
loadpid=$!
ucode /tests/loaded.uc
wait "$loadpid"
sed 's/^STORM /MIXED /' /tmp/storm9
grep -q 'PASS storm' /tmp/storm9
mem
grep -E 'ctxt_switches' /proc/"$pid"/status
cat /proc/"$pid"/schedstat
