#!/usr/bin/env python3
"""Export a consistent read-only monitoring snapshot."""

import os
import sqlite3
import tempfile

from contextlib import closing
from pathlib import Path


SOURCE = Path(
    "/var/lib/linux-dual-wan-failover/"
    "failover-metrics-collector/failover-events.db"
)

TARGET = Path(
    "/var/lib/infrastructure-ha-network/"
    "failover-events.db"
)


def export_snapshot():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)

    fd, filename = tempfile.mkstemp(
        prefix=".failover-",
        suffix=".db",
        dir=TARGET.parent,
    )

    os.close(fd)

    temporary = Path(filename)

    try:
        with closing(sqlite3.connect(
            SOURCE.as_uri() + "?mode=ro",
            uri=True,
            timeout=5,
        )) as source:

            source.execute("PRAGMA query_only=ON")

            with closing(sqlite3.connect(
                temporary,
                timeout=5,
            )) as destination:

                source.backup(destination)

                mode = destination.execute(
                    "PRAGMA journal_mode=DELETE"
                ).fetchone()[0]

                if mode.lower() != "delete":
                    raise RuntimeError(
                        "Unexpected journal mode"
                    )

                integrity = destination.execute(
                    "PRAGMA quick_check"
                ).fetchone()[0]

                if integrity != "ok":
                    raise RuntimeError(integrity)

                destination.commit()

        os.chmod(temporary, 0o644)

        os.replace(temporary, TARGET)

        print(
            "Snapshot exported:",
            TARGET,
            TARGET.stat().st_size,
            "bytes",
        )

    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    export_snapshot()
