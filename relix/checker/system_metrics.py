import psutil

def snapshot():
    return {
        "cpu": psutil.cpu_percent(interval=None),
        "mem_mb": psutil.virtual_memory().used / (1024*1024),
        "net_bytes_sent": psutil.net_io_counters().bytes_sent
    }
