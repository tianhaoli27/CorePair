"""Linux measurement guard shared by decomposition and complete-bank solver runs."""
import os
from pathlib import Path
import resource
import signal
import subprocess
import threading
import time

MIB=2**20

def available():
    mem={l.split(':')[0]:int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines()
         if l.startswith(('MemTotal:', 'MemAvailable:'))}
    total,avail=mem['MemTotal'],mem['MemAvailable']
    try:
        cap=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        if cap!='max':
            total=min(total,int(cap))
            avail=min(avail,int(cap)-int(Path('/sys/fs/cgroup/memory.current').read_text().strip()))
    except OSError: pass
    return total,avail

def measure(cmd,stdout,stderr,cpu,timeout,extra_env=None,cap_ceiling=None):
    total,initial=available()
    reserve=640*MIB
    cap=min(8*2**30,int(9.7*2**30),total,initial-reserve)
    if cap_ceiling is not None: cap=min(cap,cap_ceiling)
    clock=time.perf_counter()
    record={'argv':list(map(str,cmd)),'cpu':cpu,'timeout_s':timeout,'initial_available_bytes':initial,
            'memory_total_bytes':total,'reserve_bytes':reserve,'rlimit_as_bytes':cap,
            'utc_start_unix_ns':time.time_ns(),'guard':None}
    if cap<200*MIB:
        record['guard']={'reason':'insufficient_preflight','available_bytes':initial}
        record.update(exit_code=None,wall_s=0)
        return record
    def restrict():
        os.sched_setaffinity(0,{cpu})
        resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
    env=dict(os.environ)
    for x in ['PAIRCORE_NODES','PAIRCORE_FACTORS']:env.pop(x,None)
    env.update(MALLOC_ARENA_MAX='2',OMP_NUM_THREADS='1')
    env.update(extra_env or {})
    with stdout.open('wb') as out,stderr.open('wb') as err:
        p=subprocess.Popen(cmd,stdout=out,stderr=err,env=env,preexec_fn=restrict,start_new_session=True)
        done=threading.Event()
        def observe():
            while not done.wait(.15):
                avail=available()[1]
                reason='memory_reserve' if avail<reserve else 'time_limit' if time.perf_counter()-clock>timeout else None
                if reason:
                    record['guard']={'reason':reason,'available_bytes':avail}
                    try: os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    return
        t=threading.Thread(target=observe,daemon=True);t.start()
        _,status,usage=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
        done.set();t.join()
    record.update(exit_code=p.returncode,wall_s=time.perf_counter()-clock,peak_rss_bytes=usage.ru_maxrss*1024,
                  user_s=usage.ru_utime,system_s=usage.ru_stime)
    return record
