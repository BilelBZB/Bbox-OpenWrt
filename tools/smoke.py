from lab import VM,ram,digest,edition
from state_disk import attach,new_disk
print("initramfs",digest(ram.read_bytes()),flush=True)
v=VM("smoke",attach(new_disk()))
try:
    log=v.wait(b'LAB_READY',240)
    if '"ok": true' not in log or '"transaction": "CONFIRMED"' not in log or '"dhcp": "off"' not in log:
        raise RuntimeError(log[-500:])
    if edition in ('r10','r11','r12'):
        assert 'mana-events active=rust pid=' in log and 'OBSERVER_READY' in log
    print(log[-500:])
finally: v.close()
