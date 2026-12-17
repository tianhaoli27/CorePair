#!/usr/bin/env python3
"""OpenMP idle policy control. Reuse the active driver, gate before timing, timestamp every process."""
import banks,runner,time,csv,json,sys
from pathlib import Path
def go():
    folder=Path('results/passive')
    folder.mkdir(exist_ok=True)
    banks.D=folder
    def passive(args,n=1,env=None,timeout=180):
        begin=time.time_ns()
        cmd=['taskset','-c',('0' if n==1 else '0-'+str(n-1))]+list(map(str,args))
        env=dict(runner.os.environ,OMP_DYNAMIC='false',OMP_PROC_BIND='false',OMP_WAIT_POLICY='passive',OMP_NUM_THREADS=str(n))
        start=time.perf_counter_ns()
        child=runner.sp.run(cmd,env=env,capture_output=True,timeout=timeout)
        dt=time.perf_counter_ns()-start
        child.check_returncode()
        data=child.stdout.decode().strip().splitlines()
        end=time.time_ns()
        check=args[1]=='check' if args[0]=='build/planB' else bool(args[-1])
        row=dict(begin_ns=begin,end_ns=end,args=list(map(str,args)),check=check,threads=n)
        if not check:row['wall_ns']=dt
        runner.save(folder/'invocations.jsonl',row)
        return data,dt
    banks.run=passive
    banks.main('grqc',8,90)
if __name__=='__main__':go()
