# SPDX-License-Identifier: MIT
import argparse
from hashlib import sha256
from pathlib import Path
import struct
import sys


PACK = "BonasusArt.FPK"
FPK4 = b"FPK_\x01"
DECODE = bytes((i - 1) % 256 for i in range(256))
ENCODE = bytes((i + 1) % 256 for i in range(256))
TEETH = "art/units/animals/slothbear/animalteeth.dds"
SHIELD = "art/interface/buttons/promotions/security4buildup.dds"
STARS = "art/interface/buttons/promotions/security1buildup.dds"
BUTTON = "art/interface/buttons/promotions/security5buildup.dds"
FIRE = "art/effects/unit_damage_smoke/fx_unit_damage_fire_and_smoke.nif"
WILDFIRE = "art/terrain/features/wildfire/fx_unit_damage_fire_and_smoke.nif"
MODELS = {
    "badger": "687e4b69feae406592d8f50cc4dabdd5c9d7b0b4b25a43da999e621b4c79dffc",
    "quoll": "a801c185731edf3c72dacb2ec4b9e8f7b2f576a95c24bdac81f24f301671409e",
    "skunk": "d593a9fc278633479ff5331eb7828c4a3bd45bc5a4d9a6af439b05baa15c6da3",
    "tdevil": "37c66976b562d6fb6119594e381a54fbcaae23bfa5fc6964397284d90de7aa73",
    "wolverine": "b55fad0710e562abed2da13de4c89400e7ac6546f604eed6d84b88f4b9ed0982",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def loose(root, name):
    for part in name.split("/"):
        matches = [p for p in root.iterdir() if p.name.lower() == part.lower()]
        if not matches:
            return None
        require(len(matches) == 1, f"Ambiguous spelling of {name} in {root}")
        root = matches[0]
        require(not root.is_symlink() and root.resolve(strict=True) == root, f"Unexpected link at {root}")
    return root


def read_file(root, name, limit):
    path = loose(root, name)
    require(path and path.is_file() and path.stat().st_size <= limit, f"Missing or invalid {name} in {root}")
    return path.read_bytes()


def entries(stream, size):
    limit = min(size, 128 << 20)

    def read(count):
        require(count <= limit - stream.tell(), "FPK index exceeds file or size limit")
        data = stream.read(count)
        require(len(data) == count, "Truncated FPK index")
        return data

    def word():
        return int.from_bytes(read(4), "little")

    version = word()
    require(version == 2 or (version == 4 and read(5) == FPK4), "Unknown FPK header")
    count = word()
    require(count <= (limit - stream.tell()) // 24, "Invalid FPK entry count")
    for _ in range(count):
        length = word()
        require(0 < length < 65536, "Invalid FPK path length")
        name = read(length).translate(DECODE).lower().replace(b"\\", b"/").removeprefix(b"assets/")
        pad = -length % 4
        require(read(pad) == bytes([pad, 0, 0])[:pad], "Invalid FPK path padding")
        _, length, offset = struct.unpack("<QII", read(16))
        require(length <= size - offset, "FPK entry outside file")
        yield name.decode("latin1"), offset, length


def packed(root, sources, missing):
    wanted = sources.keys() | missing
    for name in sorted(wanted):
        require(loose(root, name) is None, f"Existing loose art at {name}")
    result = {}
    for path in sorted(root.iterdir()):
        if path.suffix.lower() != ".fpk" or path.name.lower() == PACK.lower():
            continue
        require(path.is_file() and not path.is_symlink() and path.resolve() == path, f"Invalid archive {path}")
        with path.open("rb") as stream:
            selected = []
            for name, offset, length in entries(stream, path.stat().st_size):
                if name in wanted:
                    require(name not in missing, f"{name} already supplied by {path.name}")
                    selected.append((name, offset, length))
            end = stream.tell()
            for name, offset, length in selected:
                require(name not in result, f"Ambiguous source {name}")
                require(offset >= end and 0 < length <= 1 << 20, f"Invalid source {name}")
                stream.seek(offset)
                data = stream.read(length)
                require(sha256(data).hexdigest() == sources[name], f"Unexpected version of {name}")
                result[name] = data
    absent = sorted(sources.keys() - result.keys())
    require(not absent, f"Missing required art in {root}: {', '.join(absent)}")
    return result


def rank_five(shield, stars):
    require(len(shield) == len(stars) == 5616 and shield[:128] == stars[:128]
            and shield[84:88] == b"DXT3", "Incompatible promotion buttons")


    result = bytearray(shield)
    start = 128
    for blocks, origin, widths in ((16, 11, (4, 4, 4)), (8, 5, (2, 2))):
        for row, width in enumerate(widths):
            left = (blocks - width) // 2
            for col in range(left, left + width):
                dst = start + 16 * (blocks * (1 + row) + col)
                src = start + 16 * (blocks * (origin + row) + col)
                result[dst+8:dst+16] = stars[src+8:src+16]
        start += 16 * blocks * blocks
    return bytes(result)


def caveman(assets):
    xml = read_file(assets, "XML/Units/CIV4PromotionInfos.xml", 8 << 20)
    require(sha256(xml.replace(b"\r\n", b"\n")).hexdigest() ==
            "662dc2f5b84db2233ecbfed464f36a9f3c62313085fc3ed49e9cc5d959571a59",
            "Expected Caveman2Cosmos r11687 promotions")
    required = {
        TEETH: "4c6b2f0b43d5548cae75d7da0d949438c7ceab4154165d336002299f53f37382",
        SHIELD: "fdcbdfa1d0b1eb2882a5b37792c9d3517e2496c47264beaccc9ed15df6462bec",
        STARS: "d266d7f5c1cc3d09d9bae2a8637ff518f2d8abcadfaf6057043fae315de21bc3",
    }
    required.update({f"art/units/animals/{n}/{n}.nif": digest for n, digest in MODELS.items()})
    targets = {f"art/units/animals/{n}/animalteeth.dds" for n in MODELS}
    art = packed(assets, required, targets | {BUTTON})
    return {BUTTON: rank_five(art[SHIELD], art[STARS]), **dict.fromkeys(targets, art[TEETH])}


def chronicles(assets, civ4):
    xml = read_file(assets, "XML/Misc/CIV4EffectInfos.xml", 2 << 20)
    require(sha256(xml.replace(b"\r\n", b"\n")).hexdigest() ==
            "21e9ba5b3c2d40ce33b47728d79c9e22be41615c3d55c863e081a20b487dc0c5",
            "Expected Chronicles of Mankind 1.3.4 effects")
    packed(assets, {}, {WILDFIRE})
    base = loose(civ4, "Assets")
    require(base and base.is_dir(), "Cannot locate Civilization IV assets. Specify --civ4 DIR")
    source = packed(base, {FIRE: "95dd15a0950a183cf813fe212dd2683217f1282c7500a8b0f0e6a497ccf34bf3"}, {WILDFIRE})
    return {WILDFIRE: source[FIRE]}


def archive(files):
    table = bytearray(struct.pack("<I5sI", 4, FPK4, len(files)))
    content = bytearray()
    start = len(table) + sum(20 + len(name) + (-len(name) % 4) for name in files)
    start += -start % 4
    for name, data in sorted(files.items()):
        raw = name.replace("/", "\\").encode("ascii")
        pad = -len(raw) % 4
        table.extend(struct.pack("<I", len(raw)) + raw.translate(ENCODE) + bytes([pad, 0, 0])[:pad])
        table.extend(struct.pack("<QII", 116444736000000000, len(data), start + len(content)))
        content.extend(data)
        content.extend(bytes(-len(content) % 4))
    return bytes(table) + bytes(start - len(table)) + bytes(content)


def prepare(mod, civ4=None):
    mod = mod.resolve(strict=True)
    assets = loose(mod, "Assets")
    require(assets and assets.is_dir(), "Select the mod folder containing Assets")
    receipt = loose(assets, "BonasusGameCore.source")
    if receipt:
        digest = sha256(read_file(assets, receipt.name, 4096).replace(b"\r\n", b"\n")).hexdigest()
        require(digest == "1b44de39147225edbab8de13c9f008a5874ec2af2abb2c05aa496b8a8c6566ca",
                "Expected Chronicles of Mankind 1.3.4 source receipt")
        files = chronicles(assets, (civ4 or mod.parent.parent.parent).resolve(strict=True))
    else:
        require(sha256(read_file(assets, "CvGameCoreDLL.dll", 32 << 20)).hexdigest() ==
                "d62b6fd4d13cbdbc6a28a5757ff46f500940c8bdfef5ef94a341c504943b794d",
                "Expected Caveman2Cosmos SVN r11687 or a staged Chronicles of Mankind 1.3.4 mod")
        files = caveman(assets)
    return assets, files


def save(directory, data, write):
    existing = loose(directory, PACK)
    if existing:
        require(existing.is_file() and existing.stat().st_size == len(data) and existing.read_bytes() == data,
                f"Different file already exists at {existing}")
        print(f"Already present: {existing}")
        return
    path = directory / PACK
    if not write:
        print(f"Preview only. Use --install to create {path}")
        return
    with path.open("xb") as stream:
        try:
            stream.write(data)
            stream.flush()
        except OSError:
            stream.close()
            path.unlink()
            raise
    print(f"Created {path}. Remove this file to undo the repair.")


def main():
    parser = argparse.ArgumentParser(description="Build a local art pack from your installed game and mod. Close the game first.")
    parser.add_argument("mod", type=Path, help="Caveman2Cosmos r11687 or staged Chronicles of Mankind 1.3.4 folder")
    parser.add_argument("--civ4", type=Path, help="Civilization IV folder for Chronicles installed outside Beyond the Sword/Mods")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="create a single new FPK in the mod's Assets folder")
    mode.add_argument("--output", type=Path, help="create the FPK in a separate existing directory")
    args = parser.parse_args()
    assets, files = prepare(args.mod, args.civ4)
    for name in sorted(files):
        print(name + (" (replacement icon)" if name == BUTTON else ""))
    data = archive(files)
    print(f"SHA256 {sha256(data).hexdigest()}  {PACK}")
    save(args.output.resolve(strict=True) if args.output else assets, data, args.install or bool(args.output))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"Art pack not created. {error}")
