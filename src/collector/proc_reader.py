import time
from pathlib import Path

def read_proc_meminfo():
    info = {}
    with open('/proc/meminfo','r') as f:
        for line in f:
            k,v,*_ = line.split()
            if v.endswith('kB'):
                v = v[:-2]
            try:
                info[k.rstrip(':')] = float(v)
            except:
                pass
    return info

def sample_proc(interval=1.0, duration=30):
    end = time.time() + duration
    while time.time() < end:
        mi = read_proc_meminfo()
        yield {'mem_free_kb': mi.get('MemFree', float('nan'))}
        time.sleep(interval)
