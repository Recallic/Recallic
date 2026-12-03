from .client import MemoryClient, RecallicError
from .memory import Memory
from .context import format_context, combine

__all__ = ["Memory", "MemoryClient", "RecallicError", "LocalMemory", "format_context", "combine"]


def __getattr__(name):
    if name == "LocalMemory":  # pip install "recallic[local]": the memory pipeline in this process, no server
        try:
            from recallic_engine.embedded import LocalMemory
        except ImportError as e:
            raise ImportError('LocalMemory needs the local engine: pip install "recallic[local]" (Python 3.10+)') from e
        return LocalMemory
    raise AttributeError(f"module 'recallic' has no attribute {name!r}")
