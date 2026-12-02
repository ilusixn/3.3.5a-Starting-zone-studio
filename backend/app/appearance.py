"""Dev Menu look encoding.

The byte packing is the algorithm in client/DevMenu/DevMenu_CoA.lua
(commit 66feceeaa14fb1d4668c97a7185174a391b99a8c):

    fields start at 0
    each option adds (choice % count) * factor into fields[field]
    the first five fields are the stock skin/face/hair/haircolor/facial bytes
    fields 5..12 are packed into one integer, most significant byte first

PackOutfit in src/DevMenu.cpp writes:
    race,gender,skin,face,hair,hairColor,facial, 11 armor ints, 3 weapon ints
and, when extra look bits exist, ';' + ext. The adapter sends those bits as extra=<int>.
"""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass
from pathlib import Path

from .constants import OUTFIT_ARMOR_SLOTS, OUTFIT_WEAPON_SLOTS

DATA = Path(__file__).resolve().parent / "data" / "devmenu_coa_adapter.json"

_LINE = re.compile(r'T\["(\d+):(\d+)"\]\s*=\s*\{(.*)\}\s*$')
_OPT = re.compile(r'\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*"([^"]*)"\s*\}')


@dataclass
class LookOption:
    field: int
    count: int
    factor: int
    label: str
    key: str


@dataclass
class EncodedLook:
    race_id: int
    gender: int
    choices: dict[str, int]
    look_bytes: list[int]
    extra: int
    outfit: str
    options: list[LookOption]


def load_adapter(path: Path | None = None) -> dict[int, dict[int, list[LookOption]]]:
    raw = json.loads((path or DATA).read_text(encoding="utf-8"))
    return _from_mapping(raw.get("races", raw))


def parse_adapter_lua(text: str) -> dict[int, dict[int, list[LookOption]]]:
    races: dict[int, dict[int, list[LookOption]]] = {}
    for line in text.splitlines():
        match = _LINE.match(line.strip())
        if not match:
            continue
        race, gender, body = match.groups()
        options = []
        for index, (field, count, factor, label) in enumerate(_OPT.findall(body), start=1):
            options.append(LookOption(int(field), int(count), int(factor), label, f"o{index}"))
        races.setdefault(int(race), {})[int(gender)] = options
    return races


def _from_mapping(races: dict) -> dict[int, dict[int, list[LookOption]]]:
    out: dict[int, dict[int, list[LookOption]]] = {}
    for race, genders in races.items():
        for gender, options in genders.items():
            built = []
            for index, opt in enumerate(options, start=1):
                built.append(LookOption(int(opt["field"]), int(opt["count"]), int(opt["factor"]), opt["label"], f"o{index}"))
            out.setdefault(int(race), {})[int(gender)] = built
    return out


def encode(race_id: int, gender: int, choices: dict[str, int], options: list[LookOption],
           armor: list[int] | None = None, weapons: list[int] | None = None) -> EncodedLook:
    if any(opt.count < 1 for opt in options):
        raise ValueError("An adapter option has a count below 1")
    fields = [0] * 13
    clean: dict[str, int] = {}
    for opt in options:
        choice = int(choices.get(opt.key, 0))
        if choice < 0 or choice >= opt.count:
            raise ValueError(f"{opt.label} choice {choice} is outside 0..{opt.count - 1}")
        fields[opt.field] += choice * opt.factor
        clean[opt.key] = choice
    look = [fields[i] % 256 for i in range(5)]
    extra = 0
    for index in range(12, 4, -1):
        extra = extra * 256 + (fields[index] % 256)
    armor = list(armor or [0] * 11)
    weapons = list(weapons or [0] * 3)
    if len(armor) != 11 or len(weapons) != 3:
        raise ValueError("Dev Menu outfits store 11 armor values and 3 weapon values")
    body = ",".join(str(int(v)) for v in [race_id, 1 if gender else 0, *look, *armor, *weapons])
    outfit = body if extra == 0 else f"{body};extra={extra}"
    return EncodedLook(race_id, gender, clean, look, extra, outfit, options)


def decode_outfit(outfit: str) -> dict:
    extra = 0
    body = outfit
    if ";" in outfit:
        body, ext = outfit.split(";", 1)
        if ext.startswith("extra="):
            extra = int(ext[6:])
    parts = [int(p) for p in body.split(",")]
    if len(parts) < 7 + 11 + 3:
        raise ValueError("Outfit string is shorter than the Dev Menu PackOutfit layout")
    return {
        "race_id": parts[0],
        "gender": parts[1],
        "look_bytes": parts[2:7],
        "armor": parts[7:18],
        "weapons": parts[18:21],
        "extra": extra,
    }


_ROLE_LOCK = re.compile(r"armor|uniform|belt|pauldron|shoulder|torso|legs|bracer|outfit|robe", re.I)
_VARY = re.compile(r"skin|face|hair|eye|fur|horn|color|colour|mark|pattern|beard|snout", re.I)


def varied_choices(options: list[LookOption], role: str, rng: random.Random, role_seed: int) -> dict[str, int]:
    """Vary identity options. Role-shared gear options stay on one choice per role."""
    choices: dict[str, int] = {}
    role_rng = random.Random(role_seed)
    for opt in options:
        if opt.count <= 1:
            choices[opt.key] = 0
            continue
        if _ROLE_LOCK.search(opt.label) and not _VARY.search(opt.label):
            choices[opt.key] = role_rng.randrange(opt.count)
        else:
            choices[opt.key] = rng.randrange(opt.count)
    return choices


def unique_looks(race_id: int, options_for_gender: dict[int, list[LookOption]], specs: list[tuple[str, str, int]],
                 rng: random.Random) -> list[EncodedLook]:
    """specs is (npc_id, role, gender). Raises if a requested gender has no adapter row."""
    used: set[tuple] = set()
    role_seeds = {role: rng.randrange(1, 2**30) for _, role, _ in specs}
    looks = []
    for npc_id, role, gender in specs:
        options = options_for_gender.get(gender)
        if options is None:
            raise ValueError(f"Race {race_id} has no Dev Menu adapter row for gender {gender}")
        encoded = None
        for _ in range(48):
            choices = varied_choices(options, role, rng, role_seeds[role])
            # Nudge a high-cardinality identity option so retries actually move.
            vary = [opt for opt in options if opt.count > 1 and _VARY.search(opt.label)]
            if vary and encoded is not None:
                opt = rng.choice(vary)
                choices[opt.key] = rng.randrange(opt.count)
            candidate = encode(race_id, gender, choices, options)
            key = (*candidate.look_bytes, candidate.extra, gender)
            if key not in used:
                used.add(key)
                encoded = candidate
                break
            encoded = candidate
        assert encoded is not None
        looks.append(encoded)
    return looks


def charsections_limits(rows: list[dict], race_id: int, gender: int) -> list[LookOption]:
    """Build the five stock options from CharSections rows.

    DevMenu.cpp OpOutfitRaces counts, per GenType:
      0 color -> skins, 1 type -> faces, 2 type -> facial, 3 type -> hairs and color -> hair colors.
    """
    skins = faces = hairs = colors = facials = 0
    for row in rows:
        if int(row.get("race", -1)) != race_id or int(row.get("gender", -1)) != gender:
            continue
        gen = int(row["gen_type"])
        if gen == 0:
            skins = max(skins, int(row["color"]) + 1)
        elif gen == 1:
            faces = max(faces, int(row["type"]) + 1)
        elif gen == 2:
            facials = max(facials, int(row["type"]) + 1)
        elif gen == 3:
            hairs = max(hairs, int(row["type"]) + 1)
            colors = max(colors, int(row["color"]) + 1)
    labels = [("Skin", skins), ("Face", faces), ("Hair style", hairs), ("Hair color", colors), ("Facial hair", facials)]
    options = []
    for index, (label, count) in enumerate(labels):
        if count > 0:
            options.append(LookOption(index, count, 1, label, f"o{index + 1}"))
    return options


def slot_names() -> dict[str, list[str]]:
    return {"armor": list(OUTFIT_ARMOR_SLOTS), "weapons": list(OUTFIT_WEAPON_SLOTS)}
