"""J1939-21 transport protocol: BAM (Broadcast Announce Message) reassembly.

Multi-packet broadcast messages use TP.CM (BAM, PGN 0xEC00) to announce a
long message followed by TP.DT (PGN 0xEB00) data packets of 7 bytes each.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ReassemblyBuffer:
    """Accumulator for one in-flight BAM transfer."""

    target_pgn: int
    source_address: int
    total_size: int
    total_packets: int
    chunks: dict[int, bytes] = field(default_factory=dict)

    @property
    def complete(self) -> bool:
        return len(self.chunks) >= self.total_packets


class BamReassembler:
    """Reassemble BAM multi-packet messages keyed by (target PGN, source)."""

    def __init__(self) -> None:
        self._buffers: dict[tuple[int, int], ReassemblyBuffer] = {}

    def handle_cm(self, data: bytes, source_address: int) -> ReassemblyBuffer | None:
        """Handle a TP.CM BAM announcement (first 8 bytes).

        Returns the created buffer when the control byte is BAM (0x20),
        otherwise None (e.g. RTS/CTS or connection abort).
        """
        if len(data) < 8 or data[0] != 0x20:
            return None
        total_size = data[1] | (data[2] << 8)
        total_packets = data[3]
        target_pgn = data[5] | (data[6] << 8) | (data[7] << 16)
        key = (target_pgn, source_address)
        buf = ReassemblyBuffer(
            target_pgn=target_pgn,
            source_address=source_address,
            total_size=total_size,
            total_packets=total_packets,
        )
        self._buffers[key] = buf
        return buf

    def handle_dt(self, data: bytes, source_address: int) -> bytes | None:
        """Handle one TP.DT packet. Return the full payload when complete."""
        if not data:
            return None
        seq = data[0]
        key = None
        for (pgn, sa), buf in self._buffers.items():
            if sa == source_address and not buf.complete:
                key = (pgn, sa)
                break
        if key is None:
            return None
        buf = self._buffers[key]
        if 1 <= seq <= buf.total_packets:
            buf.chunks[seq] = bytes(data[1:8])
        if buf.complete:
            payload = b"".join(buf.chunks[i] for i in range(1, buf.total_packets + 1))
            payload = payload[: buf.total_size]
            del self._buffers[key]
            return payload
        return None
