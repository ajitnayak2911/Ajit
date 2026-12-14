
"""Process-local index synchronization and health management."""

from pathlib import Path
from threading import RLock


INDEX_LOCK = RLock()

_STATES = {}


class IndexUnhealthyError(RuntimeError):
    """Database recovery could not be verified."""


class IndexState:
    """Track document revisions and database health."""

    def __init__(self):
        self._revision = 0
        self._healthy = True

    @property
    def revision(self):
        with INDEX_LOCK:
            return self._revision

    @property
    def healthy(self):
        with INDEX_LOCK:
            return self._healthy

    def require_healthy(self):
        with INDEX_LOCK:
            if not self._healthy:
                raise IndexUnhealthyError(
                    "Document index recovery could not be verified. "
                    "Administrator review is required."
                )

    def mark_committed(self):
        with INDEX_LOCK:
            self.require_healthy()
            self._revision += 1
            return self._revision

    def mark_unhealthy(self):
        with INDEX_LOCK:
            self._healthy = False


def get_index_state(database_path, collection_name):
    """Share state between pipelines using the same collection."""

    key = (
        str(Path(database_path).resolve()),
        collection_name,
    )

    with INDEX_LOCK:
        if key not in _STATES:
            _STATES[key] = IndexState()

        return _STATES[key]
