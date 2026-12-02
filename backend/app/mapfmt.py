"""Readers and a structural writer for WoW 3.3.5 WDT, ADT and WDL.

Chunk layout follows the public wowdev.wiki descriptions of the v18 files
used by client build 12340 (MVER, MPHD, MAIN, MCNK, MCVT, MAOF, MARE).
Magic bytes are stored reversed, little-endian.

The writer produces tiles this module can read back, including the MCIN index
and the world-space MCNK position the 3.3.5 client is documented to use.
Client acceptance is a separate, unchecked gate.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field


# 3.3.5 tile size used by noggit and the client. The map origin is the center,
# so tile 0,0's northwest corner sits at (ZEROPOINT, ZEROPOINT).
TILESIZE = 533.33333
CHUNKSIZE = TILESIZE / 16
ZEROPOINT = 32 * TILESIZE


def design_to_world(x: float, y: float, z: float) -> tuple[float, float, float]:
    """Design (0, 0) is the northwest corner of ADT tile 0,0.

    +x goes south and +y goes east, matching increasing tile indexes.
    World space is the 3.3.5 client space: +x north, +y west, z up.
    The conversion is its own inverse.
    """
    return (ZEROPOINT - x, ZEROPOINT - y, z)


def chunk_file_position(tile_x: int, tile_y: int, chunk_x: int, chunk_y: int, height: float) -> tuple[float, float, float]:
    """MCNK position floats, in the order noggit reads them.

    The first and third floats are world X and world Y of the chunk's
    minimum corner. The middle float is the height the MCVT offsets sit on.
    Noggit recomputes the horizontal pair from the tile and chunk index and
    keeps the middle float as the height.
    """
    xbase = tile_x * TILESIZE + chunk_x * CHUNKSIZE
    zbase = tile_y * TILESIZE + chunk_y * CHUNKSIZE
    world_x, world_y, _ = design_to_world(xbase, zbase, 0.0)
    return (world_x, height, world_y)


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
        # The middle position float is the chunk height (noggit header.ypos).
        base = self.heights[4 * 9 + 4] if len(self.heights) >= 81 else 0.0
        return self.position[1] + base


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
    mcnks = []
    for y in range(16):
        for x in range(16):
            offset = 0.0
            if heights and y < len(heights) and x < len(heights[y]):
                offset = float(heights[y][x])
            mcnks.append(_mcnk(index_x, index_y, x, y, base_z + offset, area_id))
    mver = chunk("MVER", struct.pack("<I", 18))
    mtex = chunk("MTEX", b"\x00")
    # MCIN is 256 records of absolute offset, full chunk size, flags, pad.
    # The client finds each MCNK through this table. wowdev: offsets in MHDR
    # are relative to the first byte of the MHDR data.
    mhdr_data = len(mver) + 8
    mcin_magic = len(mver) + 8 + 64
    mtex_magic = mcin_magic + 8 + 256 * 16
    cursor = mtex_magic + len(mtex)
    entries = []
    for blob in mcnks:
        entries.append(struct.pack("<IIII", cursor, len(blob), 0, 0))
        cursor += len(blob)
    mcin = chunk("MCIN", b"".join(entries))
    # flags, mcin, mtex, mmdx, mmid, mwmo, mwid, mddf, modf, mfbo, mh2o, mtxf,
    # then mamp (and 3 pad bytes) and three unused uint32s.
    header = struct.pack(
        "<12I",
        0,
        mcin_magic - mhdr_data,
        mtex_magic - mhdr_data,
        0, 0, 0, 0, 0, 0, 0, 0, 0,
    )
    header += struct.pack("<4I", 0, 0, 0, 0)
    if len(header) != 64:
        raise RuntimeError(f"MHDR packed to {len(header)} bytes")
    return b"".join([mver, chunk("MHDR", header), mcin, mtex, *mcnks])


def _mcnk(tile_x: int, tile_y: int, index_x: int, index_y: int, z: float, area_id: int) -> bytes:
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
    mcse = chunk("MCSE", b"")
    ofs_sound = base + len(mcvt) + len(mcnr) + len(mcly)
    header += pred + noeffect
    # Empty MCSE so ofsSndEmitters points at a real chunk. Count stays 0.
    header += struct.pack("<IIII", ofs_sound, 0, 0, 0)
    px, py, pz = chunk_file_position(tile_x, tile_y, index_x, index_y, z)
    header += struct.pack("<fff", px, py, pz)
    header += struct.pack("<III", 0, 0, 0)  # ofsMCCV, ofsMCLV, pad
    if len(header) != 128:
        raise RuntimeError(f"MCNK header packed to {len(header)} bytes")
    body = header + mcvt + mcnr + mcly + mcse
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
