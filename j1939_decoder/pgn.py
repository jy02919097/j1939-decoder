"""Catalogue of common J1939 PGNs and their SPN signal definitions.

Only frequently used PGNs are included.  A signal is stored as
``(spn, name, start_bit, length, resolution, offset, unit)`` where
``start_bit`` follows the J1939 little-endian (Intel) bit numbering.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    """One SPN (suspect parameter number) carried inside a PGN."""

    spn: int
    name: str
    start_bit: int
    bit_length: int
    resolution: float = 1.0
    offset: float = 0.0
    unit: str = ""


@dataclass(frozen=True)
class PgnDef:
    """Definition of a parameter group number."""

    pgn: int
    name: str
    pgn_name: str
    length: int
    signals: tuple[Signal, ...]


def _s(spn, name, start, length, res=1.0, off=0.0, unit=""):
    return Signal(spn, name, start, length, res, off, unit)


PGN_CATALOGUE: dict[int, PgnDef] = {}


def _register(pgn, name, pgn_name, length, signals) -> None:
    PGN_CATALOGUE[pgn] = PgnDef(pgn, name, pgn_name, length, tuple(signals))


# --- Transport layer (PDU1) ----------------------------------------------
_register(0xEC00, "TP.Connection Management", "TP.CM", 8, (
    _s(0, "Control Byte", 0, 8),
    _s(0, "Total Message Size", 8, 16),
    _s(0, "Total Packets", 24, 8),
    _s(0, "PGN Being Transmitted", 40, 24),
))

_register(0xEB00, "TP.Data Transfer", "TP.DT", 8, (
    _s(0, "Sequence Number", 0, 8),
))

# --- Vehicle / engine (PDU2 broadcast) -----------------------------------
_register(0xF004, "Electronic Engine Controller 1", "EEC1", 8, (
    _s(190, "Engine Speed", 16, 16, 0.125, 0.0, "rpm"),
    _s(513, "Actual Engine Percent Torque", 0, 8, 1.0, -125.0, "%"),
    _s(168, "Engine Torque", 40, 16, 1.0, -32000.0, "N·m"),
    _s(92, "Engine Load at Current Speed", 32, 8, 1.0, 0.0, "%"),
))

_register(0xF003, "Electronic Engine Controller 2", "EEC2", 8, (
    _s(102, "Engine Intake Manifold #1 Pressure", 0, 16, 0.5, 0.0, "kPa"),
    _s(105, "Engine Intake Manifold Temperature", 16, 16, 0.03125, -273.0, "degC"),
    _s(106, "Engine Boost Pressure", 32, 16, 0.5, 0.0, "kPa"),
))

_register(0xF005, "Electronic Engine Controller 3", "EEC3", 8, (
    _s(110, "Engine Coolant Temperature", 0, 8, 1.0, -40.0, "degC"),
    _s(174, "Engine Fuel Temperature", 8, 8, 1.0, -40.0, "degC"),
    _s(175, "Engine Oil Temperature", 16, 16, 0.03125, -273.0, "degC"),
))

_register(0xFEF1, "CCVS1 - Vehicle Speed", "CCVS1", 8, (
    _s(84, "Wheel-Based Vehicle Speed", 0, 16, 1.0 / 256.0, 0.0, "km/h"),
    _s(86, "Cruise Control Speed", 24, 16, 1.0 / 256.0, 0.0, "km/h"),
))

_register(0xFEEE, "LFC - Fuel Economy", "LFC", 8, (
    _s(183, "Fuel Rate", 0, 16, 0.05, 0.0, "L/h"),
    _s(185, "Instantaneous Fuel Economy", 32, 16, 0.05, 0.0, "km/L"),
    _s(186, "Average Fuel Economy", 48, 16, 0.05, 0.0, "km/L"),
))

_register(0xFECA, "DM1 - Active Diagnostic Trouble Codes", "DM1", 8, (
    _s(0, "Lamp Status", 0, 8),
    _s(0, "DTC SPN", 8, 19),
    _s(0, "Failure Mode Indicator", 32, 5),
))


def get_pgn(pgn: int) -> PgnDef | None:
    """Return the definition for ``pgn`` or None when not in the catalogue."""
    return PGN_CATALOGUE.get(pgn)


def list_pgns() -> list[PgnDef]:
    """Return all registered PGN definitions, sorted by PGN value."""
    return [PGN_CATALOGUE[k] for k in sorted(PGN_CATALOGUE)]
