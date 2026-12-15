"""Run on the Linux source over SSH, sending the snapshot to stdout."""

import fcntl
import hashlib
import os
import stat
import sys


def snapshot(path):
    pending_byte = 0x40000000
    shared_first = pending_byte + 2
    shared_size = 510
    limit = 32 * 1024 * 1024
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME
    with os.fdopen(os.open(path, flags), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("The SQLite source must be a regular file")
        fcntl.lockf(source, fcntl.LOCK_SH | fcntl.LOCK_NB, 1, pending_byte)
        try:
            fcntl.lockf(source, fcntl.LOCK_SH | fcntl.LOCK_NB, shared_size, shared_first)
        finally:
            fcntl.lockf(source, fcntl.LOCK_UN, 1, pending_byte)

        header = source.read(100)
        if header[:16] != b"SQLite format 3\x00" or header[18:20] != b"\x01\x01":
            raise ValueError("Expected a SQLite database in rollback mode")
        for suffix in ("-journal", "-wal", "-shm"):
            if os.path.lexists(path + suffix):
                raise ValueError("SQLite sidecar present: " + suffix)
        current = os.stat(path)
        if (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("The SQLite source was replaced")
        source.seek(0)
        contents = source.read(limit + 1)
        if len(contents) != current.st_size or len(contents) > limit:
            raise ValueError("Unexpected SQLite file size")

    # The shared lock is released before any transfer over the network.
    sys.stdout.buffer.write(contents)
    sys.stdout.buffer.flush()
    print(hashlib.sha256(contents).hexdigest(), file=sys.stderr)


if __name__ == "__main__":
    snapshot(sys.argv[1])
