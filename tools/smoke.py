from lab import VM,ram,digest
print("initramfs",digest(ram.read_bytes()),flush=True)
v=VM("smoke")
try:
    log=v.wait(b'LAB_READY',160)
    if '"ok": true' not in log and '"ok":true' not in log: raise RuntimeError(log[-500:])
    print(log[-500:])
finally: v.close()
