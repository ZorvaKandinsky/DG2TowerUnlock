# Defense Grid 2 Tower Item Unlocker

A small browser tool that adds tower augmentations ("tower items") to a Defense Grid 2 profile file. Choose everything at level 5, upgrade only the items you already own, or pick items and levels one by one.

**Use it here: https://zorvakandinsky.github.io/DG2TowerUnlock/**

Unofficial fan tool. Not affiliated with Hidden Path Entertainment. Use at your own risk and keep a backup.

## Is it safe?

- It runs entirely in your browser. Your profile file is never uploaded, and the page makes no network requests.
- It is a single plain HTML file (`index.html`), so you can read every line. There is no installer and no executable.
- Your original file is never modified. The page gives you a new copy to download.
- If you pick a file that does not look like a Defense Grid 2 profile, it refuses and changes nothing.

## How to use it

1. In Steam, open the game's Properties, then General, and turn off Steam Cloud saves.
2. Close Defense Grid 2 and Steam.
3. Back up the whole `profile` folder at `<your Steam folder>\userdata\<your ID>\221540\remote\profile`.
4. Open the page, drop in `user.profile`, choose your items and download the new file.
5. Rename your old `user.profile` to `user.profile.original`, move any `user.profile.bak` out of the folder, and put the new file in as `user.profile`.
6. Start the game and check a tower's loadout screen.

To undo, delete the new file and rename `user.profile.original` back, or restore your backup folder.

## What was tested

Worked out by comparing real profile files from the Steam version of the game, **build 22933020**. Other platforms and builds are untested, and a future game update may break it.

## How the profile stores items

Reverse-engineered from a handful of real profiles, not officially documented.

- The profile is a binary file. Owned items are a list of little-endian 32-bit integers stored right after the string `normal`, laid out as `[type = 3][count][id][id]...`.
- Every drop is appended to the list as a new id. Older entries stay, and the loadout screen shows the highest level owned for each item.
- Item id = `tower * 1000 + slot * 10 + level`, where level is 1 to 5.
- Tower digits: 1 Gun, 2 Inferno, 3 Laser, 4 Cannon, 5 Temporal, 6 Meteor, 7 Concussion, 8 Missile, 9 Tesla.
- Slots are even numbers starting at 0, in the order the items appear on the loadout screen. Temporal uses slots 0, 4 and 6. There are 42 items in total.
- Rewriting the list changes the file length, and the game accepts that.

## Command-line version

`dg2_items.py` does the same job from a terminal and needs only Python 3.

```
python dg2_items.py user.profile                      # list what you own
python dg2_items.py user.profile --upgrade 5          # raise owned items to level 5
python dg2_items.py user.profile --unlock-all --level 5
python dg2_items.py user.profile --add 1005           # add one specific id
python dg2_items.py user.profile --remove 7065        # delete an entry
```

It never overwrites the input. It writes `user.profile.new` for you to install.

## Files

- `index.html`: the web tool
- `dg2_items.py`: the command-line version
- `LICENSE`: MIT

## License

MIT. See `LICENSE`.
