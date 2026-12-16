#!/usr/bin/env python3
"""
dg2_items.py - list / edit the tower-item inventory in a Defense Grid 2 'user.profile'.

What it relies on (found by comparing real profiles, NOT officially documented):
  * The inventory is a list of 32-bit little-endian ints stored right after the
    string "normal":   [type=3][count][id][id]...
  * It behaves like an acquisition log: every drop is APPENDED as a new id, older
    entries stay, and the loadout screen shows the highest level owned per slot.
  * Item id = TOWER*1000 + SLOT*10 + LEVEL
        TOWER: 1 gun, 4 cannon, 5 temporal, 6 meteor, 7 concussion, 9 tesla  (confirmed)
               2 inferno, 3 laser, 8 missile (all confirmed)
        SLOT : even numbers 00,02,04,... one per item type
        LEVEL: 1-5

The script NEVER overwrites the input: it writes a new file (default: <input>.new).

Examples:
  python dg2_items.py user.profile                         # list inventory
  python dg2_items.py user.profile --add 1005              # Chemical Tipped Bullets -> level 5
  python dg2_items.py user.profile --replace 1003 1005    # same-size edit (safest first test)
  python dg2_items.py user.profile --unlock-all --towers gun cannon meteor tesla --level 5
  python dg2_items.py user.profile --remove 7065            # delete an entry that doesn't exist
  python dg2_items.py user.profile --upgrade 5             # every owned item -> level 5
  python dg2_items.py user.profile --unlock inferno --slots 0 2 4 6 8 --level 1
"""
import argparse
import struct
import sys

TOWERS = {1: "gun", 2: "inferno", 3: "laser", 4: "cannon", 5: "temporal",
          6: "meteor", 7: "concussion", 8: "missile", 9: "tesla"}
NAMES = {  # tower*100+slot -> name, confirmed from loadout screenshots and profile diffs
    # gun
    100: "Chemical Tipped Bullets", 102: "Shield Piercing Rounds", 104: "Tachyon Bullets",
    106: "Priority Target Strongest", 108: "Shield Buster", 110: "Scatter Shot",
    # inferno
    200: "Torch Bearer", 202: "Liquid Fire", 204: "Priority Target Strongest",
    206: "Shield Eroder", 208: "Concentrated Fire",
    # laser
    300: "Shield Piercer", 302: "Shield Splitter", 304: "Tachyon Beam",
    306: "Priority Target Strongest", 308: "Wide Beam",
    # missile
    800: "Priority Target Strongest", 802: "Chemical Tipped Warhead", 804: "Temporal Missile",
    806: "Shrapnel Warhead", 808: "Bonus Versus Fastest",
    # cannon
    400: "Depth Charge", 402: "Chemical Tipped Ordnance", 404: "Priority Target Strongest",
    406: "Tachyon Shells", 408: "Shield Buster Shells", 410: "Cluster Cannon Ordnance",
    412: "Airburst Ordnance",
    # temporal (slots 2 and 8 do not exist)
    500: "Core Speed Booster",
    504: "Increased Slowdown", 506: "Heavier Burden",
    # meteor
    600: "Priority Target Strongest", 602: "Fire Ball", 604: "Cluster", 606: "Plasmaball",
    # concussion (slot 6 does not exist)
    700: "Depth Charge", 702: "Fire Bombs", 704: "Shield Buster Bombs",
    # tesla
    900: "Depth Charger", 902: "Shield Cracker", 904: "Priority Target Strongest", 906: "Shocker",
}


# valid slots per tower (all confirmed in game; concussion slot 6 and temporal slot 2 do not exist)
SLOTS = {"gun": range(0, 11, 2), "inferno": range(0, 9, 2), "laser": range(0, 9, 2),
         "cannon": range(0, 13, 2), "meteor": range(0, 7, 2), "missile": range(0, 9, 2),
         "tesla": range(0, 7, 2), "concussion": [0, 2, 4],
         "temporal": [0, 4, 6]}  # 42 items in total across the nine towers


def find_inventory(d: bytes):
    pos = 0
    while True:
        i = d.find(b"normal", pos)
        if i < 0:
            sys.exit("Could not find the inventory list in this file.")
        p = i + 6
        if p + 8 <= len(d):
            t, c = struct.unpack_from("<II", d, p)
            if t == 3 and 0 < c < 500 and p + 8 + 4 * c <= len(d):
                vals = struct.unpack_from("<%dI" % c, d, p + 8)
                if all(1000 <= v <= 9999 for v in vals):
                    return p, c, list(vals)
        pos = i + 1


def describe(item):
    tower, slot, level = item // 1000, (item // 10) % 100, item % 10
    return f"{item}  {TOWERS.get(tower, '?'):<11} slot {slot:02d}  level {level}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("profile")
    ap.add_argument("--add", nargs="*", type=int, default=[], metavar="ID", help="item ids to append")
    ap.add_argument("--upgrade", type=int, choices=range(1, 6), metavar="1-5",
                    help="append a level-N copy of every owned slot (if not already at that level)")
    ap.add_argument("--unlock", choices=TOWERS.values(), help="tower to add new slots for (use with --slots)")
    ap.add_argument("--remove", nargs="*", type=int, default=[], metavar="ID",
                    help="delete entries (e.g. an id that turned out not to exist), e.g. --remove 7065")
    ap.add_argument("--unlock-all", action="store_true",
                    help="add every slot 0..max for the towers in --towers (default: all) at --level")
    ap.add_argument("--towers", nargs="*", choices=TOWERS.values(), default=None,
                    help="limit --unlock-all to these towers")
    ap.add_argument("--slots", nargs="*", type=int, default=[], help="even slot numbers, e.g. 0 2 4 6")
    ap.add_argument("--level", type=int, default=1, choices=range(1, 6), help="level for --unlock (default 1)")
    ap.add_argument("--replace", nargs=2, type=int, action="append", default=[], metavar=("OLD", "NEW"),
                    help="change an existing id in place (file size stays identical), e.g. --replace 1003 1005")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()

    d = open(a.profile, "rb").read()
    p, count, items = find_inventory(d)
    print(f"Inventory: {count} entries (list at byte offset {p:#x})")
    best = {}
    for it in items:
        best[it // 10] = max(best.get(it // 10, 0), it % 10)
    for it in sorted(items):
        key = it // 10
        tag = "" if it % 10 == best[key] else "  (superseded)"
        print("  ", describe(it), "  ", NAMES.get(key, ""), tag, sep="")

    new = list(items)
    def add(i):
        if i in new:
            print(f"skip {i}: already present")
            return
        if not (1000 <= i <= 9999) or i // 1000 not in TOWERS or i % 10 not in range(1, 6):
            sys.exit(f"Bad id {i}")
        new.append(i)

    for old, nw in a.replace:
        if old not in new:
            sys.exit(f"--replace: {old} is not in the inventory")
        if not (1000 <= nw <= 9999) or nw // 1000 not in TOWERS or nw % 10 not in range(1, 6):
            sys.exit(f"Bad id {nw}")
        new[new.index(old)] = nw
    for i in a.add:
        add(i)
    if a.upgrade:
        for key in sorted(best):
            if best[key] < a.upgrade:
                add(key * 10 + a.upgrade)
    if a.unlock:
        tcode = {v: k for k, v in TOWERS.items()}[a.unlock]
        for s in a.slots:
            add(tcode * 1000 + s * 10 + a.level)

    if a.unlock_all:
        tcode = {v: k for k, v in TOWERS.items()}
        for t in (a.towers or list(TOWERS.values())):
            for slot in SLOTS[t]:
                if (tcode[t] * 100 + slot) not in best or best[tcode[t] * 100 + slot] < a.level:
                    add(tcode[t] * 1000 + slot * 10 + a.level)

    for r in a.remove:
        if r in new:
            new = [x for x in new if x != r]
        else:
            print(f"--remove: {r} is not in the inventory")

    if new == items:
        return
    out = d[:p] + struct.pack("<II", 3, len(new)) + struct.pack("<%dI" % len(new), *new) \
        + d[p + 8 + 4 * count:]
    path = a.out or a.profile + ".new"
    open(path, "wb").write(out)
    print(f"\nWrote {path}: {len(new)} entries, {len(out)} bytes (was {len(d)}).")
    print("Back up your real profile first, then copy this over user.profile with the game closed.")


if __name__ == "__main__":
    main()
