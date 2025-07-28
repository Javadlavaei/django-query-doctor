from __future__ import annotations

import os
import traceback

IGNORED_MARKERS = (
    os.sep + "site-packages" + os.sep,
    os.sep + "dist-packages" + os.sep,
    os.sep + "lib" + os.sep + "python",
    os.sep + "query_doctor" + os.sep,
)


def capture_callsite() -> str | None:
    frames = traceback.extract_stack()
    for frame in reversed(frames[:-1]):
        filename = frame.filename
        if any(marker in filename for marker in IGNORED_MARKERS):
            continue
        if filename.startswith("<"):
            continue
        short_name = os.path.basename(filename)
        return f"{short_name}:{frame.lineno} in {frame.name}"
    return None
