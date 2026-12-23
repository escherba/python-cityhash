"""Type stubs for the cityhashcrc extension module (x86-64 with SSE4.2 only)."""

from typing import Any, List

__version__: str
__all__: List[str]

# str (hashed as UTF-8) or any object supporting the buffer protocol.
# Typed as Any because some buffer types (e.g. older NumPy arrays) do not
# declare the protocol in their own type hints.
_Data = Any

def CityHashCrc128(data: _Data) -> int: ...
def CityHashCrc128WithSeed(data: _Data, seed: int = ...) -> int: ...
def CityHashCrc256Bytes(data: _Data) -> bytes: ...
