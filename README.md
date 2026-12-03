# j1939-decoder

一个轻量、零依赖的 SAE J1939 CAN 报文解码库，面向商用车仪表、CAN 调试与自动化测试场景。

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## 为什么做这个

做商用车仪表和 CAN 调试时，经常需要把 29 位扩展 CAN ID 拆成 PGN/源地址，再把 8 字节数据按 SPN 定义解成物理量（转速、车速、扭矩、故障码）。现成的库要么太重、要么绑定特定硬件。这个库只做一件事：**把一帧 J1939 报文解成人能读懂的信号**，纯 Python 标准库，不依赖 python-can 或任何硬件。

## 功能

- 29-bit CAN ID 解析：priority / DP / PF / PS / SA / PGN，区分 PDU1 与 PDU2
- 常用 PGN 目录：EEC1、EEC2、EEC3、CCVS1、LFC、DM1、TP.CM、TP.DT
- SPN 信号解码：按 J1939 小端位序提取，应用分辨率与偏移量换算成工程量
- BAM 多帧重组：TP.CM 广播公告 + TP.DT 数据帧
- CLI：`decode` / `pgns` / `build-id` 三个子命令

## 安装

```bash
pip install -e .
```

或直接把 `j1939_decoder/` 目录放进项目里用，没有第三方依赖。

## 用法

### Python API

```python
from j1939_decoder import parse_can_id, decode_frame, format_frame

cid = parse_can_id(0x18F00400)          # EEC1, SA=0x00
frame = decode_frame(cid, bytes.fromhex("0000401F00000000"))
print(format_frame(frame))
```

输出：

```
PGN 0xF004 (Electronic Engine Controller 1)  SA=0x00
  SPN 190   Engine Speed                                 1000 rpm
  SPN 513   Actual Engine Percent Torque                 -125 %
  SPN 168   Engine Torque                              -32000 N·m
  SPN 92    Engine Load at Current Speed                    0 %
```

### 命令行

```bash
# 解一帧
j1939-decode decode 0x18F00400 "00 00 40 1F 00 00 00 00"

# 列 PGN 目录
j1939-decode pgns

# 由 PGN 反算 CAN ID
j1939-decode build-id 0xFEF1 --sa 0x00 --priority 6
```

### BAM 多帧重组

```python
from j1939_decoder import BamReassembler

rx = BamReassembler()
rx.handle_cm(bytes([0x20, 0x09, 0, 2, 0xFF, 0x04, 0xF0, 0x00]), 0x33)
rx.handle_dt(bytes([1, 1, 2, 3, 4, 5, 6, 7]), 0x33)
payload = rx.handle_dt(bytes([2, 8, 9, 0, 0, 0, 0, 0]), 0x33)
assert payload == bytes([1, 2, 3, 4, 5, 6, 7, 8, 9])
```

## 测试

```bash
pip install pytest
python -m pytest -q
```

## 注意事项

- PGN 目录是精选的常用子集，不覆盖全部 J1939-71。未收录的 PGN 会返回 `None`，不影响 ID 解析。
- 位序遵循 J1939 的小端（Intel）约定：`start_bit` 是信号最低位在整个 8 字节数据里的位置。
- 这是一个解析工具，不接硬件、不做总线收发。采集请配合 SocketCAN / CANable / 厂商设备使用。

## License

MIT
