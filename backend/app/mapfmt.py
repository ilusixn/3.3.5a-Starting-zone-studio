"""Readers and a structural writer for WoW 3.3.5 WDT, ADT and WDL.

Chunk layout follows the public wowdev.wiki descriptions of the v18 files
used by client build 12340 (MVER, MPHD, MAIN, MCNK, MCVT, MAOF, MARE).
Magic bytes are stored reversed, little-endian.

The writer produces tiles this module can read back. It does not claim the
12340 client will load them. Client acceptance is a separate, unchecked gate.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field


def _magic(tag: str) -> bytes:
    return tag[::-1].encode("ascii")


def chunk(tag: str, data: bytes) -> bytes:
    return _magic(tag) + struct.pack("<I", len(data)) + data


def iter_chunks(data: bytes):
    pos = 0
    while pos + 8 <= len(data):
        tag = data[pos : pos + 4][::-1].decode("latin1")
        size = struct.unpack_from("<I", data, pos + 4)[0]
        start = pos + 8
        end = start + size
        if end > len(data):
            break
        yield tag, data[start:end], pos
        pos = end


@dataclass
class AdtChunk:
    index_x: int
    index_y: int
    area_id: int
    position: tuple[float, float, float]
    heights: list[float]
    flags: int
    n_layers: int
    has_liquid: bool

    @property
    def center_height(self) -> float:
        # Outer 9x9 is stored first. Vertex (4, 4) is the chunk center.
        base = self.heights[4 * 9 + 4] if len(self.heights) >= 81 else 0.0
        return self.position[2] + base


@dataclass
class AdtInfo:
    path: str
    version: int | None
    textures: list[str] = field(default_factory=list)
    doodad_bytes: int = 0
    wmo_bytes: int = 0
    chunks: list[AdtChunk] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def doodad_estimate(self) -> int:
        # WotLK MDDF placement records are 36 bytes. Reported as an estimate.
        return self.doodad_bytes // 36 if self.doodad_bytes else 0

    @property
    def wmo_estimate(self) -> int:
        return self.wmo_bytes // 64 if self.wmo_bytes else 0


@dataclass
class WdtInfo:
    path: str
    version: int | None
    present: list[tuple[int, int]] = field(default_factory=list)
    uses_global_wmo: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass
class WdlInfo:
    path: str
    version: int | None
    tiles: int = 0
    heights_sample: list[float] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _cstring_block(data: bytes) -> list[str]:
    parts = data.split(b"\x00")
    return [p.decode("utf-8", "replace") for p in parts if p]


def read_adt(data: bytes, path: str = "") -> AdtInfo:
    info = AdtInfo(path=path, version=None)
    for tag, body, _ in iter_chunks(data):
        if tag == "MVER" and len(body) >= 4:
            info.version = struct.unpack_from("<I", body, 0)[0]
        elif tag == "MTEX":
            info.textures = _cstring_block(body)
        elif tag == "MDDF":
            info.doodad_bytes = len(body)
        elif tag == "MODF":
            info.wmo_bytes = len(body)
        elif tag == "MCNK":
            chunk_info = _read_mcnk(body)
            if chunk_info:
                info.chunks.append(chunk_info)
            else:
                info.warnings.append("MCNK header was shorter than 128 bytes and was skipped")
    if info.version not in (None, 18):
        info.warnings.append(f"ADT MVER is {info.version}, not the 3.3.5 value 18")
    return info


def _read_mcnk(body: bytes) -> AdtChunk | None:
    # `body` starts at the header. Offsets in the header are relative to the
    # MCNK magic, which is 8 bytes before `body`.
    if len(body) < 128:
        return None
    flags, ix, iy = struct.unpack_from("<III", body, 0)
    n_layers = struct.unpack_from("<I", body, 0x0C)[0]
    ofs_height = struct.unpack_from("<I", body, 0x14)[0]
    area_id = struct.unpack_from("<I", body, 0x34)[0]
    size_liquid = struct.unpack_from("<I", body, 0x64)[0]
    px, py, pz = struct.unpack_from("<fff", body, 0x68)
    heights: list[float] = []
    # ofs_height points at the MCVT magic from the start of the MCNK chunk.
    rel = ofs_height - 8
    if 0 <= rel <= len(body) - 8:
        mver_tag = body[rel : rel + 4][::-1].decode("latin1", "replace")
        msize = struct.unpack_from("<I", body, rel + 4)[0]
        if mver_tag == "MCVT" and rel + 8 + msize <= len(body):
            raw = body[rel + 8 : rel + 8 + msize]
            count = len(raw) // 4
            heights = list(struct.unpack(f"<{count}f", raw[: count * 4]))
    if not heights:
        for tag, sub, _ in iter_chunks(body):
            if tag == "MCVT":
                count = len(sub) // 4
                heights = list(struct.unpack(f"<{count}f", sub[: count * 4]))
                break
    liquid = bool(flags & 0xC) or size_liquid > 8
    return AdtChunk(ix, iy, area_id, (px, py, pz), heights, flags, n_layers, liquid)


def read_wdt(data: bytes, path: str = "") -> WdtInfo:
    info = WdtInfo(path=path, version=None)
    for tag, body, _ in iter_chunks(data):
        if tag == "MVER" and len(body) >= 4:
            info.version = struct.unpack_from("<I", body, 0)[0]
        elif tag == "MPHD" and len(body) >= 4:
            flags = struct.unpack_from("<I", body, 0)[0]
            info.uses_global_wmo = bool(flags & 1)
        elif tag == "MAIN":
            if len(body) < 4096 * 8:
                info.warnings.append(f"MAIN is {len(body)} bytes, expected {4096 * 8}")
            count = min(4096, len(body) // 8)
            for i in range(count):
                flags = struct.unpack_from("<I", body, i * 8)[0]
                if flags & 1:
                    info.present.append((i % 64, i // 64))
    return info


def read_wdl(data: bytes, path: str = "") -> WdlInfo:
    info = WdlInfo(path=path, version=None)
    for tag, body, _ in iter_chunks(data):
        if tag == "MVER" and len(body) >= 4:
            info.version = struct.unpack_from("<I", body, 0)[0]
        elif tag == "MAOF" and len(body) >= 4:
            offs = struct.unpack(f"<{len(body)//4}I", body[: (len(body)//4)*4 ])
            info.tiles = sum(1 for o in offs if o)
        elif tag == "MARE" and not info.heights_sample and len(body) >= 2:
            # 17*17 + 16*16 = 545 int16 heights. Scale matches ADT heights.
            n = min(545, len(body) // 2)
            info.heights_sample = [v / 1.0 for v in struct.unpack(f"<{n}h", body[: n * 2])]
    return info


def write_flat_adt(
    index_x: int,
    index_y: int,
    *,
    base_z: float = 0.0,
    heights: list[list[float]] | None = None,
    area_id: int = 0,
) -> bytes:
    """Write one ADT whose 256 MCNK chunks carry a height grid.

    `heights`, when given, is a 16x16 list of chunk-center offsets added to base_z.
    Sub-chunk offsets are relative to the MCNK magic, which is the wowdev rule.
    """
    parts = [chunk("MVER", struct.pack("<I", 18))]
    # MHDR is filled after the other chunks exist. Offsets below are absolute
    # from the start of the file, which is one of the two conventions in the
    # public notes. The reader does not need them; it scans chunk magics.
    mhdr_placeholder = len(b"".join(parts))
    parts.append(chunk("MHDR", b"\x00" * 64))
    mtex_at = sum(len(p) for p in parts)
    parts.append(chunk("MTEX", b"\x00"))
    chunks_at = sum(len(p) for p in parts)
    for y in range(16):
        for x in range(16):
            offset = 0.0
            if heights and y < len(heights) and x < len(heights[y]):
                offset = float(heights[y][x])
            parts.append(_mcnk(x, y, base_z + offset, area_id))
    blob = b"".join(parts)
    # Record MHDR offsets as distances from the first byte of the MHDR data,
    # which is magic+size (8) into the MHDR chunk.
    mhdr_data = mhdr_placeholder + 8
    flags = 0
    offsets = [0] * 16
    # ofsMCIN unused, ofsMTEX, then model chunks unused.
    offsets[1] = mtex_at - mhdr_data
    header = struct.pack("<I", flags) + struct.pack("<15I", *offsets[:15])
    header = header[:64].ljust(64, b"\x00")
    return blob[: mhdr_placeholder + 8] + header + blob[mhdr_placeholder + 8 + 64 :]


def _mcnk(index_x: int, index_y: int, z: float, area_id: int) -> bytes:
    # 9x9 outer then 8x8 inner. A flat chunk stores zeros; z lives in the header.
    rel = [0.0] * 145
    mcvt = chunk("MCVT", struct.pack("<145f", *rel))
    normals = bytearray()
    for _ in range(145):
        normals += bytes((0, 0, 127))
    mcnr = chunk("MCNR", bytes(normals))
    mcly = chunk("MCLY", struct.pack("<4I", 0, 0, 0, 0))
    header_size = 128
    base = 8 + header_size
    ofs_height = base
    ofs_normal = base + len(mcvt)
    ofs_layer = ofs_normal + len(mcnr)
    flags = 0
    # predTex 16 bytes, noEffect 8 bytes inside the header.
    pred = b"\x00" * 16
    noeffect = b"\x00" * 8
    header = struct.pack(
        "<IIIIIIIIIIIII",
        flags,
        index_x,
        index_y,
        1,  # nLayers
        0,  # nDoodadRefs
        ofs_height,
        ofs_normal,
        ofs_layer,
        0,  # ofsRefs
        0,  # ofsAlpha
        0,  # sizeAlpha
        0,  # ofsShadow
        0,  # sizeShadow
    )
    header += struct.pack("<II", area_id, 0)
    header += struct.pack("<HH", 0, 0)  # holes, unknown
    header += pred + noeffect
    header += struct.pack("<IIII", 0, 0, 0, 0)  # sound, liquid
    header += struct.pack("<fff", float(index_x) * (533.33333 / 16), float(index_y) * (533.33333 / 16), float(z))
    header += struct.pack("<III", 0, 0, 0)  # ofsMCCV, ofsMCLV, pad
    if len(header) != 128:
        raise RuntimeError(f"MCNK header packed to {len(header)} bytes")
    body = header + mcvt + mcnr + mcly
    return chunk("MCNK", body)


def write_wdt(tiles: list[tuple[int, int]]) -> bytes:
    main = bytearray(4096 * 8)
    for x, y in tiles:
        if not (0 <= x < 64 and 0 <= y < 64):
            continue
        struct.pack_into("<II", main, (y * 64 + x) * 8, 1, 0)
    return b"".join([
        chunk("MVER", struct.pack("<I", 18)),
        chunk("MPHD", struct.pack("<8I", 0, 0, 0, 0, 0, 0, 0, 0)),
        chunk("MAIN", bytes(main)),
    ])


def write_wdl_from_heights(tile_heights: list[tuple[int, int, float]]) -> bytes:
    """One low-resolution MARE per listed tile. Heights are int16 ADT units."""
    maof = bytearray(64 * 64 * 4)
    mares = []
    cursor = 0
    # MAOF offsets are file positions. We fill them after the header sizes are known.
    header = chunk("MVER", struct.pack("<I", 18))
    maof_chunk = chunk("MAOF", bytes(maof))
    body_start = len(header) + len(maof_chunk)
    cursor = body_start
    mare_blobs = []
    for x, y, z in tile_heights:
        if not (0 <= x < 64 and 0 <= y < 64):
            continue
        vals = [int(max(-32768, min(32767, round(z))))] * 545
        blob = chunk("MARE", struct.pack("<545h", *vals))
        struct.pack_into("<I", maof, (y * 64 + x) * 4, cursor)
        mare_blobs.append(blob)
        cursor += len(blob)
    return header + chunk("MAOF", bytes(maof)) + b"".join(mare_blobs)
