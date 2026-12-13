import ctypes,sys,subprocess
from contextlib import contextmanager
@contextmanager
def active():
    # Keep the host awake only during a running lab job. No display or plan change.
    request=ctypes.windll.kernel32.SetThreadExecutionState
    if not request(0x80000001):raise OSError('system execution request')
    try:yield
    finally:request(0x80000000)
if __name__=='__main__':
    with active():
        sys.exit(subprocess.call([sys.executable,'-u',*sys.argv[1:]]))
