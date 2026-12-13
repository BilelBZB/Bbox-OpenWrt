import ctypes as c,struct
K=c.windll.kernel32
def topology():
 n=c.c_ulong()
 K.GetSystemCpuSetInformation(None,0,c.byref(n),None,0)
 b=c.create_string_buffer(n.value)
 if not K.GetSystemCpuSetInformation(b,n,c.byref(n),None,0):raise c.WinError()
 t=[];j=0
 while j<n.value:
  size,kind,idx,group,lp,core,llc,numa,eff,flags=struct.unpack_from('<IIIH6B',b,j)
  if not group and not kind:t.append((lp,core,eff,flags))
  j+=size
 return t

import time,json,shutil,subprocess
from datetime import datetime,timezone
from pathlib import Path as P

def stamp():
 return datetime.now(timezone.utc).isoformat()
def log(stage,**values):
 row=dict(utc=stamp(),stage=stage,**values)
 P('reports').mkdir(exist_ok=True)
 with P('reports/night12.jsonl').open('a',encoding='utf8') as f:
  f.write(json.dumps(row)+'\n')
 print(row,flush=True)
def selected():
 # Two distinct top-class physical cores, one SMT sibling per core.
 t=topology()
 best=max(a[2] for a in t)
 cores={}
 for lp,core,eff,flags in t:
  if eff==best and not flags&2:cores.setdefault(core,lp)
 if len(cores)<2:raise RuntimeError('two available cores required')
 return sorted(cores.values())[-2:]
def bind(proc):
 mask=sum(1<<n for n in selected())
 if not K.SetProcessAffinityMask(c.c_void_p(int(proc._handle)),c.c_size_t(mask)):raise c.WinError()
 return mask
def awake():
 t=c.c_ulonglong()
 if not K.QueryUnbiasedInterruptTime(c.byref(t)):raise c.WinError()
 return t.value/1e7
def ticks():
 t=[c.c_ulonglong() for _ in range(3)]
 if not K.GetSystemTimes(*map(c.byref,t)):raise c.WinError()
 return t[0].value,t[1].value+t[2].value
def load(a,b):
 return round(100*(1-(b[0]-a[0])/(b[1]-a[1])),3)
def guard():
 free=shutil.disk_usage('.').free
 if free<10*2**30:raise RuntimeError('insufficient free disk')
 if free<30*2**30:log('disk alert',bytes=free)
 for attempt in range(6):
  # tasklist restricts enumeration to the lab executable. Never kill another VM.
  other=b'qemu-system-x86_64.exe' in subprocess.check_output(['tasklist','/FI','IMAGENAME eq qemu-system-x86_64.exe','/NH','/FO','CSV']).lower()
  t=time.monotonic();u=awake();a=ticks()
  time.sleep(5)
  busy=load(a,ticks())
  gap=round(time.monotonic()-t-(awake()-u),3)
  log('preflight',busy=busy,resume_gap=gap,concurrent=other,free=free)
  if not other and abs(gap)<1 and busy<=30:return busy
  time.sleep(15)
 raise RuntimeError('host busy, suspended or another VM present; preserve checkpoint')
class Monitor:
 def __init__(self):
  self.start=time.monotonic_ns()
  self.base=awake()
  self.serial=[]
  self.counters=[]
  self.last=ticks()
  self.last_time=self.start
  self.tail=b''
 def attach(self,proc):
  self.mask=bind(proc)
 def observe(self,b):
  t=time.monotonic_ns()
  if t-self.last_time>=2_000_000_000:
   new=ticks()
   self.counters.append([round((t-self.start)/1e9,3),load(self.last,new)])
   self.last=new;self.last_time=t
  lines=(self.tail+b).split(b'\n')
  self.tail=lines.pop()[-512:]
  for line in lines:
   for name in (b'Linux version',b'init: - preinit',b'procd: - init',b'READY_TIME ',b'PHASE ',b'OBSERVER_READY',b'LAB_READY',b'END_R8'):
    if name in line:
     self.serial.append([name.decode().strip(),round((t-self.start)/1e9,6)])
     break
 def report(self):
  return dict(mask=self.mask,serial=self.serial,load_series=self.counters,
              suspend_s=round((time.monotonic_ns()-self.start)/1e9-(awake()-self.base),3))

class Performance:
    """Read-only PDH counters, English API independent of Windows locale."""
    def __init__(self):
        self.pdh=c.windll.pdh
        self.q=c.c_void_p()
        self.counters={}
        self.status=self.pdh.PdhOpenQueryW(None,None,c.byref(self.q))
        if self.status:return
        for lp in selected():
            for field in ('Processor Frequency','% Processor Performance','% Processor Time'):
                path=rf'\Processor Information(0,{lp})\{field}'
                h=c.c_void_p()
                rc=self.pdh.PdhAddEnglishCounterW(self.q,path,None,c.byref(h))
                if rc:self.status=rc
                else:self.counters[str(lp)+' '+field]=h
        self.pdh.PdhCollectQueryData(self.q)
    def sample(self):
        class Value(c.Structure):
            _fields_=[('status',c.c_ulong),('number',c.c_double)]
        row={}
        if self.q and not self.pdh.PdhCollectQueryData(self.q):
            for name,h in self.counters.items():
                v=Value()
                rc=self.pdh.PdhGetFormattedCounterValue(h,0x8200,None,c.byref(v))
                row[name]=round(v.number,2) if not rc and v.status in (0,1) else None
        return row
    def close(self):
        if self.q:
            self.pdh.PdhCloseQuery(self.q)
            self.q=c.c_void_p()
