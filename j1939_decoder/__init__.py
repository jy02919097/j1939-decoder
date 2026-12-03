"""j1939-decoder: a small, dependency-free J1939 CAN frame decoder.

Quick start::

    from j1939_decoder import parse_can_id, decode_frame

    cid = parse_can_id(0x18F00400)
    frame = decode_frame(cid, bytes.fromhex("0000000000000000"))
"""
from .can_id import CanId, build_can_id, parse_can_id
from .decoder import DecodedFrame, DecodedSignal, decode_frame, decode_signal, extract_bits
from .pgn import PgnDef, Signal, get_pgn, list_pgns
from .tp import BamReassembler, ReassemblyBuffer

__version__ = "0.1.0"

__all__ = [
    "CanId",
    "DecodedFrame",
    "DecodedSignal",
    "PgnDef",
    "Signal",
    "ReassemblyBuffer",
    "BamReassembler",
    "build_can_id",
    "parse_can_id",
    "decode_frame",
    "decode_signal",
    "extract_bits",
    "get_pgn",
    "list_pgns",
    "__version__",
]
