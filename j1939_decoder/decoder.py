"""Decode J1939 CAN frames into engineering-unit signal values."""
from __future__ import annotations

from dataclasses import dataclass

from .can_id import CanId, parse_can_id
from .pgn import PgnDef, get_pgn


@dataclass(frozen=True)
class DecodedSignal:
    """A single decoded SPN with its physical value."""

    spn: int
    name: str
    value: float
    unit: str


@dataclass(frozen=True)
class DecodedFrame:
    """Decoded result of one J1939 CAN frame."""

    can_id: CanId
    pgn: int
    pgn_name: str
    source_address: int
    signals: tuple[DecodedSignal, ...]


def extract_bits(data: bytes, start_bit: int, bit_length: int) -> int:
    """Extract an Intel-style (little-endian) bit field from a byte string.

    J1939 packs signals LSB-first: ``start_bit`` is the bit position of the
    least significant bit, counted from bit 0 of byte 0.
    """
    value = 0
    for i in range(bit_length):
        pos = start_bit + i
        byte_index, bit_index = divmod(pos, 8)
        if byte_index >= len(data):
            raise ValueError(
                f"bit field start={start_bit} len={bit_length} exceeds "
                f"{len(data) * 8} bits of data"
            )
        value |= ((data[byte_index] >> bit_index) & 1) << i
    return value


def decode_signal(data: bytes, definition) -> DecodedSignal:
    """Decode one :class:`~j1939_decoder.pgn.Signal` from frame data."""
    raw = extract_bits(data, definition.start_bit, definition.bit_length)
    value = raw * definition.resolution + definition.offset
    return DecodedSignal(
        spn=definition.spn,
        name=definition.name,
        value=round(value, 6),
        unit=definition.unit,
    )


def decode_frame(can_id: int | CanId, data: bytes) -> DecodedFrame | None:
    """Decode a J1939 frame.

    Returns None when the PGN is not present in the catalogue (the frame is
    still a valid J1939 frame, we simply do not know its signals).
    """
    cid = parse_can_id(can_id) if isinstance(can_id, int) else can_id
    definition: PgnDef | None = get_pgn(cid.pgn)
    if definition is None:
        return None
    signals = tuple(decode_signal(data, sig) for sig in definition.signals)
    return DecodedFrame(
        can_id=cid,
        pgn=cid.pgn,
        pgn_name=definition.name,
        source_address=cid.sa,
        signals=signals,
    )


def format_frame(frame: DecodedFrame) -> str:
    """Human-readable rendering of a decoded frame."""
    lines = [
        f"PGN 0x{frame.pgn:04X} ({frame.pgn_name})  SA=0x{frame.source_address:02X}"
    ]
    for sig in frame.signals:
        unit = f" {sig.unit}" if sig.unit else ""
        lines.append(f"  SPN {sig.spn:<5} {sig.name:<36} {sig.value:>12g}{unit}")
    return "\n".join(lines)
