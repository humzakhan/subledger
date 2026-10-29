"""Best-effort local process RSS and device VRAM sampling, no shell."""
from __future__ import annotations

import ctypes
import os
import subprocess
import threading
from pathlib import Path


class Sampler:
    def __init__(self, pid: int | None):
        self.pid = pid
        self.stop = threading.Event()
        self.peak_rss = None
        self.peak_vram = None
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def rss(self) -> int | None:
        if not self.pid: return None
        if os.name != 'nt':
            try:
                text = Path(f'/proc/{self.pid}/status').read_text()
                return int(text.split('VmRSS:')[1].split()[0])*1024
            except (OSError,IndexError,ValueError): return None
        class Counters(ctypes.Structure):
            _fields_ = [('cb',ctypes.c_ulong),('faults',ctypes.c_ulong)] + [(k,ctypes.c_size_t) for k in
                ('peak_working','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile')]
        kernel = ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel.OpenProcess(0x410,False,self.pid)
        if not handle: return None
        try:
            counters = Counters(); counters.cb = ctypes.sizeof(counters)
            fn = ctypes.WinDLL('psapi').GetProcessMemoryInfo
            fn.argtypes = [ctypes.c_void_p,ctypes.c_void_p,ctypes.c_ulong]
            return counters.working if fn(handle,ctypes.byref(counters),counters.cb) else None
        finally: kernel.CloseHandle(handle)

    def loop(self) -> None:
        while not self.stop.is_set():
            rss = self.rss()
            if rss is not None: self.peak_rss = max(self.peak_rss or 0,rss)
            try:
                result = subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],
                    capture_output=True,text=True,timeout=2,creationflags=0x08000000 if os.name=='nt' else 0)
                values = [int(v.strip()) for v in result.stdout.splitlines()]
                if values: self.peak_vram = max(self.peak_vram or 0,max(values))
            except (OSError,subprocess.TimeoutExpired,ValueError): pass
            self.stop.wait(.5)

    def start(self) -> None:
        self.thread.start()

    def finish(self) -> dict:
        self.stop.set(); self.thread.join(timeout=3)
        return {'peak_process_rss_bytes':self.peak_rss,'peak_device_vram_mib':self.peak_vram,
                'server_pid':self.pid,'sample_period_s':.5,'vram_scope':'max whole-device usage; includes other processes'}
