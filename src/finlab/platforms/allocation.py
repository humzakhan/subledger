"""Narrow inherited syscall policy for fixed-inode, size-limited worker writes.

File-size limits do not bound fallocate(KEEP_SIZE). Deny allocation/extent,
extended-attribute and asynchronous-write entry points; use ordinary bounded
read/write only. This is not a general syscall allowlist or a capability probe.
"""

from __future__ import annotations

import ctypes
import errno
import os

from finlab.errors import FinlabError

ALLOCATION_POLICY = "fixed-output-allocation-v1"
# Linux native syscall tables: x86_64 and asm-generic (aarch64).
# ioctl, xattr writes, legacy AIO setup/submit, fallocate, copy_file_range,
# io_uring setup. Reject later syscall additions until explicitly reviewed.
_NATIVE = {
    "x86_64": (0xC000003E, (16, 188, 189, 190, 206, 209, 285, 326, 425)),
    "aarch64": (0xC00000B7, (0, 2, 5, 6, 7, 29, 47, 285, 425)),
}


def allocation_policy() -> dict:
    """Return the declared native policy without installing or probing it."""
    machine = os.uname().machine
    if machine not in _NATIVE:
        raise FinlabError("runtime_architecture_unsupported", "Allocation confinement requires native x86_64 or aarch64.")
    arch, denied = _NATIVE[machine]
    return {"version": ALLOCATION_POLICY, "audit_arch": arch,
            "denied_syscalls": list(denied), "max_reviewed_syscall": 450}


class _Filter(ctypes.Structure):
    _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte),
                ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]


class _Program(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ushort), ("filters", ctypes.POINTER(_Filter))]


def confine_allocations() -> None:
    """Install before READY/importing document libraries; failure always refuses."""
    policy = allocation_policy()
    if len(os.listdir("/proc/self/task")) != 1:
        raise FinlabError("runtime_allocation_policy_unavailable", "Allocation policy must precede worker threads.")
    # Classic seccomp BPF: validate native ABI, load nr, reject unreviewed/compat
    # numbers, reject specific allocation operations, permit the remaining ABI.
    kill = 0x80000000  # SECCOMP_RET_KILL_PROCESS
    deny = 0x00050000 | errno.EPERM  # SECCOMP_RET_ERRNO
    instructions = [(0x20, 0, 0, 4),  # LD W ABS seccomp_data.arch
                    (0x15, 1, 0, policy["audit_arch"]), (0x06, 0, 0, kill),
                    (0x20, 0, 0, 0),  # LD W ABS seccomp_data.nr
                    (0x35, 0, 1, 451), (0x06, 0, 0, deny)]  # JGE
    for number in policy["denied_syscalls"]:
        instructions.extend(((0x15, 0, 1, number), (0x06, 0, 0, deny)))
    instructions.append((0x06, 0, 0, 0x7FFF0000))  # SECCOMP_RET_ALLOW
    filters = (_Filter * len(instructions))(*(_Filter(*row) for row in instructions))
    program = _Program(len(instructions), filters)
    libc = ctypes.CDLL(None, use_errno=True)
    prctl = libc.prctl
    prctl.restype = ctypes.c_int
    prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                     ctypes.c_ulong, ctypes.c_ulong]
    if prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise FinlabError("runtime_allocation_policy_unavailable", "Cannot enforce worker no-new-privileges policy.")
    address = ctypes.cast(ctypes.pointer(program), ctypes.c_void_p).value
    if address is None or prctl(22, 2, address, 0, 0) != 0:  # PR_SET_SECCOMP / FILTER
        raise FinlabError("runtime_allocation_policy_unavailable", "Cannot enforce worker allocation confinement.")
