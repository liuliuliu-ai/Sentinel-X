from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml

TYPE_MAP = {
    "u8": ("B", "uint8_t", 1),
    "u16": ("H", "uint16_t", 2),
    "u32": ("I", "uint32_t", 4),
    "i16": ("h", "int16_t", 2),
}


def load_spec(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "protocol_version" not in data or "messages" not in data:
        raise ValueError("invalid protocol specification")
    return data


def render_python(spec: dict[str, Any]) -> str:
    lines = [
        '"""Generated from protocol/messages.yaml. Do not edit manually."""',
        "",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "from struct import Struct",
        "from typing import Final",
        "",
        f"PROTOCOL_VERSION: Final[int] = {int(spec['protocol_version'])}",
        'HEADER_STRUCT: Final[Struct] = Struct("<BBB")',
        "",
        "@dataclass(frozen=True, slots=True)",
        "class MessageSpec:",
        "    can_id: int",
        "    direction: str",
        "    fields: tuple[str, ...]",
        "    payload_struct: Struct",
        "",
        "    @property",
        "    def frame_size(self) -> int:",
        "        return HEADER_STRUCT.size + self.payload_struct.size",
        "",
        "MESSAGE_SPECS: Final[dict[str, MessageSpec]] = {",
    ]
    for name, message in spec["messages"].items():
        fields = tuple(field["name"] for field in message["fields"])
        format_string = "<" + "".join(TYPE_MAP[field["type"]][0] for field in message["fields"])
        lines.extend(
            [
                f'    "{name}": MessageSpec(',
                f"        can_id={int(message['can_id'])},",
                f'        direction="{message["direction"]}",',
                f"        fields={fields!r},",
                f'        payload_struct=Struct("{format_string}"),',
                "    ),",
            ]
        )
    lines.extend(
        [
            "}",
            "",
            "CAN_IDS: Final[dict[str, int]] = {",
            "    name: message.can_id for name, message in MESSAGE_SPECS.items()",
            "}",
            "",
            "def encode_message(",
            "    name: str, sequence: int, flags: int = 0, **values: int",
            ") -> bytes:",
            "    spec = MESSAGE_SPECS[name]",
            "    if not 0 <= sequence <= 0xFF:",
            '        raise ValueError("sequence must fit in uint8")',
            "    if not 0 <= flags <= 0xFF:",
            '        raise ValueError("flags must fit in uint8")',
            "    missing = [field for field in spec.fields if field not in values]",
            "    extra = sorted(set(values) - set(spec.fields))",
            "    if missing or extra:",
            '        raise ValueError(f"field mismatch: missing={missing}, extra={extra}")',
            "    payload = spec.payload_struct.pack(*(values[field] for field in spec.fields))",
            "    return HEADER_STRUCT.pack(PROTOCOL_VERSION, sequence, flags) + payload",
            "",
            "def decode_message(name: str, raw: bytes) -> tuple[int, int, dict[str, int]]:",
            "    spec = MESSAGE_SPECS[name]",
            "    if len(raw) != spec.frame_size:",
            '        raise ValueError(f"{name} frame must be {spec.frame_size} bytes")',
            "    version, sequence, flags = HEADER_STRUCT.unpack_from(raw)",
            "    if version >> 4 != PROTOCOL_VERSION >> 4:",
            '        raise ValueError(f"unsupported protocol major version: {version:#04x}")',
            "    unpacked = spec.payload_struct.unpack_from(raw, HEADER_STRUCT.size)",
            "    return sequence, flags, dict(zip(spec.fields, unpacked, strict=True))",
            "",
        ]
    )
    return "\n".join(lines)


def render_c(spec: dict[str, Any]) -> str:
    lines = [
        "/* Generated from protocol/messages.yaml. Do not edit manually. */",
        "#ifndef SX_PROTOCOL_GENERATED_H",
        "#define SX_PROTOCOL_GENERATED_H",
        "",
        "#include <stdint.h>",
        "",
        f"#define SX_PROTOCOL_VERSION 0x{int(spec['protocol_version']):02X}U",
    ]
    for name, message in spec["messages"].items():
        lines.append(f"#define SX_CAN_ID_{name} 0x{int(message['can_id']):03X}U")
    lines.extend(["", "#pragma pack(push, 1)"])
    for name, message in spec["messages"].items():
        struct_name = f"sx_{name.lower()}_frame_t"
        lines.extend(
            [
                "typedef struct {",
                "    uint8_t version;",
                "    uint8_t sequence;",
                "    uint8_t flags;",
            ]
        )
        payload_size = 0
        for field in message["fields"]:
            _, c_type, size = TYPE_MAP[field["type"]]
            payload_size += size
            lines.append(f"    {c_type} {field['name']};")
        lines.extend([f"}} {struct_name};", ""])
        assertion = (
            f"_Static_assert(sizeof({struct_name}) == {payload_size + 3}U, "
            f'"Unexpected {name} frame size");'
        )
        lines.append(assertion)
        lines.append("")
    lines.extend(["#pragma pack(pop)", "", "#endif", ""])
    return "\n".join(lines)


def write_or_check(path: Path, content: str, check: bool) -> bool:
    current = path.read_text(encoding="utf-8") if path.exists() else None
    if current == content:
        return True
    if check:
        print(f"out of date: {path}")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    print(f"generated: {path}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    spec = load_spec(root / "protocol" / "messages.yaml")
    outputs = (
        (
            root / "software" / "edge" / "src" / "sentinel_x" / "generated_protocol.py",
            render_python(spec),
        ),
        (root / "firmware" / "include" / "sx_protocol_generated.h", render_c(spec)),
    )
    valid = all(write_or_check(path, content, args.check) for path, content in outputs)
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
