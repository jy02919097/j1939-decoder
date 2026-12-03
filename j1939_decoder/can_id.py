"""29-bit J1939 CAN identifier parsing.

J1939 uses the extended (29-bit) CAN identifier, which encodes priority,
data page, PDU format/specific and source address.  This module decodes
those fields and derives the PGN, following SAE J1939-21.

Bit layout (29-bit ID, MSB -> LSB):

    | P(3) | R | DP | PF(8) | PS(8) | SA(8) |

- PDU1 (PF < 0xF0): PGN = (DP << 16) | (PF << 8); PS is the destination address.
- PDU2 (PF >= 0xF0): PGN = (DP << 16) | (PF << 8) | PS (group extension).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanId:
    """Decoded J1939 CAN identifier."""

    raw: int
    priority: int
    reserved: int
    data_page: int
    pf: int
    ps: int
    sa: int
    pgn: int
    is_pdu1: bool

    @property
    def destination_address(self) -> int | None:
        """Destination address for PDU1 messages, None for PDU2 broadcasts."""
        return self.ps if self.is_pdu1 else None

    @property
    def source_address(self) -> int:
        """Alias for :attr:`sa`."""
        return self.sa

    def __str__(self) -> str:
        kind = "PDU1" if self.is_pdu1 else "PDU2"
        return (
            f"0x{self.raw:08X} P={self.priority} DP={self.data_page} "
            f"PGN=0x{self.pgn:04X} SA=0x{self.sa:02X} {kind}"
        )


def parse_can_id(raw: int) -> CanId:
    """Parse a 29-bit extended CAN ID into its J1939 fields.

    Args:
        raw: The 29-bit extended CAN identifier (0 .. 0x1FFFFFFF).

    Raises:
        ValueError: If ``raw`` is outside the 29-bit range.
    """
    if not 0 <= raw <= 0x1FFFFFFF:
        raise ValueError(f"CAN ID out of 29-bit range: {raw:#x}")

    priority = (raw >> 26) & 0x07
    reserved = (raw >> 25) & 0x01
    data_page = (raw >> 24) & 0x01
    pf = (raw >> 16) & 0xFF
    ps = (raw >> 8) & 0xFF
    sa = raw & 0xFF

    is_pdu1 = pf < 0xF0
    if is_pdu1:
        pgn = (data_page << 16) | (pf << 8)
    else:
        pgn = (data_page << 16) | (pf << 8) | ps

    return CanId(
        raw=raw,
        priority=priority,
        reserved=reserved,
        data_page=data_page,
        pf=pf,
        ps=ps,
        sa=sa,
        pgn=pgn,
        is_pdu1=is_pdu1,
    )


def build_can_id(pgn: int, source_address: int = 0x00,
                 priority: int = 6, destination_address: int | None = None) -> int:
    """Build a 29-bit extended CAN ID from PGN and address fields.

    For PDU1 PGNs (PF < 0xF0) a destination address must be supplied.
    """
    if not 0 <= pgn <= 0xFFFF:
        raise ValueError("PGN out of range")
    data_page = (pgn >> 16) & 0x01
    pf = (pgn >> 8) & 0xFF
    ps = (pgn & 0xFF) if pf >= 0xF0 else (destination_address or 0x00)
    if pf < 0xF0 and destination_address is None:
        raise ValueError("PDU1 PGN requires destination_address")
    return (
        ((priority & 0x07) << 26)
        | (data_page << 24)
        | (pf << 16)
        | (ps << 8)
        | (source_address & 0xFF)
    )
