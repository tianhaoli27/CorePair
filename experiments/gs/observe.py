#!/usr/bin/env python3
"""Optional sidecar observing local benchmark file events. These are never the timers."""
import os,struct,ctypes,time,json,select,pathlib
lib=ctypes.CDLL(None,use_errno=True)
fd=lib.inotify_init1(os.O_CLOEXEC)
if fd<0:raise OSError(ctypes.get_errno())
files={}
for p in ['build/bench','build/planB','build/build_factors','results']:
    wd=lib.inotify_add_watch(fd,os.fsencode(p),0x8 if p=='results' else 0x30)
    if wd<0:raise OSError(ctypes.get_errno())
    files[wd]=p
with open('tmp/observe.jsonl','a') as out:
    def log(**fields):print(json.dumps(fields),file=out,flush=True)
    log(begin_ns=time.time_ns())
    while not pathlib.Path('tmp/observe.stop').exists():
        if not select.select([fd],[],[],5)[0]:continue
        data=os.read(fd,65536)
        epoch=time.time_ns()
        i=0
        while i<len(data):
            wd,mask,cookie,n=struct.unpack_from('iIII',data,i)
            i+=16
            name=data[i:i+n].split(b'\0')[0].decode()
            i+=n
            if wd not in files:continue
            event={0x8:'write-close',0x10:'read-close',0x20:'open'}.get(mask,'other')
            if files[wd]=='results':
                if not name.endswith('.jsonl'):continue
                path=pathlib.Path('results')/name
                log(epoch_ns=epoch,file=name,event=event,line_count=sum(1 for x in path.open()))
            else:
                log(epoch_ns=epoch,file=files[wd],event=event)
