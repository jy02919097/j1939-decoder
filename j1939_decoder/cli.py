"""Command line interface for j1939-decoder."""
from __future__ import annotations

import argparse
import sys

from .can_id import build_can_id, parse_can_id
from .decoder import decode_frame, format_frame
from .pgn import list_pgns


def _parse_hex(text: str) -> bytes:
    cleaned = text.replace(" ", "").replace("#", "").replace("0x", "")
    if len(cleaned) % 2:
        raise ValueError("hex string must have even length")
    return bytes.fromhex(cleaned)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="j1939-decode",
        description="Decode a J1939 CAN frame (29-bit ID + up to 8 data bytes).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_decode = sub.add_parser("decode", help="decode one frame")
    p_decode.add_argument("can_id", help="extended CAN ID, e.g. 0x18FEF100")
    p_decode.add_argument("data", help="data bytes as hex, e.g. '00 00 00 00 00 00 00 00'")

    sub.add_parser("pgns", help="list known PGN definitions")

    p_build = sub.add_parser("build-id", help="build a 29-bit CAN ID from a PGN")
    p_build.add_argument("pgn", help="PGN in hex, e.g. 0xFEF1")
    p_build.add_argument("--sa", default="0x00", help="source address (hex)")
    p_build.add_argument("--priority", type=int, default=6)
    p_build.add_argument("--da", default=None, help="destination address for PDU1 (hex)")

    args = parser.parse_args(argv)

    if args.command == "decode":
        try:
            cid = parse_can_id(int(args.can_id, 0))
            data = _parse_hex(args.data)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"CAN ID: {cid}")
        result = decode_frame(cid, data)
        if result is None:
            print(f"PGN 0x{cid.pgn:04X} is not in the local catalogue.")
            return 1
        print(format_frame(result))
        return 0

    if args.command == "pgns":
        for d in list_pgns():
            print(f"0x{d.pgn:04X}  {d.pgn_name:<8} {d.name}  ({len(d.signals)} signals)")
        return 0

    if args.command == "build-id":
        try:
            value = build_can_id(
                int(args.pgn, 0),
                source_address=int(args.sa, 0),
                priority=args.priority,
                destination_address=int(args.da, 0) if args.da else None,
            )
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"0x{value:08X}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
