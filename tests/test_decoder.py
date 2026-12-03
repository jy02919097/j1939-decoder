"""Tests for j1939-decoder. Run: python -m pytest -q"""
from __future__ import annotations

import pytest

from j1939_decoder import (
    BamReassembler,
    build_can_id,
    decode_frame,
    extract_bits,
    get_pgn,
    parse_can_id,
)


def test_parse_can_id_pdu2():
    # 0x18FEF100: priority 6, DP 0, PF 0xFE, PS 0xF1, SA 0x00
    cid = parse_can_id(0x18FEF100)
    assert cid.priority == 6
    assert cid.data_page == 0
    assert cid.pf == 0xFE
    assert cid.ps == 0xF1
    assert cid.sa == 0x00
    assert cid.is_pdu1 is False
    assert cid.pgn == 0xFEF1


def test_parse_can_id_pdu1():
    # Priority 6, PF=0xEA (PDU1), PS=0xF1 is the destination, SA=0x00.
    cid = parse_can_id(0x18EAF100)
    assert cid.is_pdu1 is True
    assert cid.pgn == 0xEA00
    assert cid.destination_address == 0xF1
    assert cid.source_address == 0x00


def test_parse_can_id_range():
    with pytest.raises(ValueError):
        parse_can_id(0x20000000)


def test_build_can_id_roundtrip():
    value = build_can_id(0xFEF1, source_address=0x00, priority=6)
    assert value == 0x18FEF100
    assert parse_can_id(value).pgn == 0xFEF1


def test_extract_bits():
    # 0x34 = 0b00110100; 4 bits starting at bit 2 -> 0b1101 = 13
    assert extract_bits(bytes([0x34]), 2, 4) == 0b1101


def test_decode_engine_speed():
    # EEC1 PGN 0xF004: engine speed SPN 190 at bits 16-31, res 0.125 rpm.
    # raw 0x1F40 (8000) * 0.125 = 1000 rpm
    data = bytes([0, 0, 0x40, 0x1F, 0, 0, 0, 0])
    frame = decode_frame(0x18F00400, data)
    assert frame is not None
    assert frame.pgn == 0xF004
    speed = next(s for s in frame.signals if s.spn == 190)
    assert speed.value == 1000.0
    assert speed.unit == "rpm"


def test_decode_unknown_pgn():
    assert decode_frame(0x18FFFF00, b"\x00" * 8) is None


def test_catalogue_has_core_pgns():
    for pgn in (0xF004, 0xFEF1, 0xFECA, 0xEC00):
        assert get_pgn(pgn) is not None


def test_bam_reassembly():
    rx = BamReassembler()
    # TP.CM BAM: control 0x20, size 9 bytes, 2 packets, target PGN 0xF004
    cm = bytes([0x20, 0x09, 0x00, 0x02, 0xFF, 0x04, 0xF0, 0x00])
    buf = rx.handle_cm(cm, source_address=0x33)
    assert buf is not None and buf.total_packets == 2

    assert rx.handle_dt(bytes([1, 1, 2, 3, 4, 5, 6, 7]), 0x33) is None
    payload = rx.handle_dt(bytes([2, 8, 9, 0, 0, 0, 0, 0]), 0x33)
    assert payload == bytes([1, 2, 3, 4, 5, 6, 7, 8, 9])
