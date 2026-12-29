# Wrecked Fallout 2

![A nuclear bomb levels Vault City](docs/12-nuclear-bomb-levels-vault-city.gif)

Wrecked Fallout 2 is a Fallout 2 mod where explosions break things. It is a modified version of [Fallout 2 Community Edition](https://github.com/alexbatalov/fallout2-ce) (fallout2-ce) for Windows; the last version for macOS is 1.0.3. You need your own copy of the game; this repository has no game files.

- Grenades, rockets and dynamite blow holes in walls, knock down scenery and break through roofs.
- Debris flies in each wall's own material: stone crumbles, wood splinters, metal tears with sparks, glass shatters and tents tear into rags.
- Whatever a blast leaves hanging in the air comes down.
- Craters, scorch marks and rubble stay on the ground, and the damage is kept in your saves.
- X calls an orbital beam down at the cursor; it follows the cursor for two seconds, burning through roofs and setting off blasts.
- G drops a meteor on the cursor; it breaks more, and wider, than any explosion.
- K puts a tactical nuclear bomb in your inventory. Use it like dynamite. It destroys everything around it, quest items too, so save first.

The beam and the meteor are the game's own explosions: they throw people back and hurt everyone near, the player too.

## In action

<table>
<tr><td><img src="docs/11-nuclear-bomb-levels-redding.gif" width="100%" alt="A nuclear bomb levels Redding"><br>A nuclear bomb levels Redding</td><td><img src="docs/02-beam-breaks-brick-building-corner.gif" width="100%" alt="The beam breaks a brick building"><br>The beam breaks a brick building</td></tr>
<tr><td><img src="docs/01-meteors-smash-wooden-shacks.gif" width="100%" alt="Meteors smash wooden shacks"><br>Meteors smash wooden shacks</td><td><img src="docs/05-beam-and-meteor-break-roof-from-above.gif" width="100%" alt="Roofs break from above"><br>Roofs break from above</td></tr>
<tr><td><img src="docs/06-meteor-blows-apart-house-in-woods.gif" width="100%" alt="A house in the woods blown apart"><br>A house in the woods blown apart</td><td><img src="docs/03-beam-hits-wooden-house.gif" width="100%" alt="The beam burns a wooden house"><br>The beam burns a wooden house</td></tr>
<tr><td><img src="docs/04-beam-hits-brahmin-pen.gif" width="100%" alt="The beam hits the brahmin pen"><br>The beam hits the brahmin pen</td><td><img src="docs/07-meteors-hit-geckos-in-wasteland.gif" width="100%" alt="Meteors vs geckos"><br>Meteors vs geckos</td></tr>
<tr><td><img src="docs/08-rocket-blows-hole-in-brick-wall.gif" width="100%" alt="A rocket blows a hole in a brick wall"><br>A rocket blows a hole in a brick wall</td><td><img src="docs/09-dynamite-blows-open-store-wall.gif" width="100%" alt="Dynamite blows open a metal wall"><br>Dynamite blows open a metal wall</td></tr>
</table>

Gameplay video with the mod, no commentary: [Klamath](https://youtu.be/dT1YmInorLg).

Website: [breakvanilla.com/mods/wrecked-fallout-2](https://breakvanilla.com/mods/wrecked-fallout-2/). Videos: [youtube.com/@BreakVanilla](https://www.youtube.com/@BreakVanilla).

## Install

Download the zip from the [latest release](https://github.com/breakvanilla/fallout-2-wrecked/releases/latest) and follow the `README.txt` in it ([`wrecked/package/README.txt`](wrecked/package/README.txt)). On a Mac, take the Mac zip from [1.0.3](https://github.com/breakvanilla/fallout-2-wrecked/releases/tag/v1.0.3), the last version for macOS.

## What is in this repository

- `patches/`: the mod's changes to fallout2-ce, one patch per part: build settings and the program's name (`01-build`), the mod itself in the new files `src/destruct.cc` and `src/destruct.h` (`02-destruct`), its hooks into the game's explosions, drawing, maps and saves, with more sounds playing at once, a bigger art cache and a faster cache lookup (`03-game-hooks`), mouse and trackpad input and finding the game folder (`04-input-and-platform`), the hidden test runs (`05-test-runs`), the damage of dynamite and plastic explosives with their timer set, which fallout2-ce leaves out (`06-armed-explosives`), the WRECKED menu, which opens from the Esc menu and lists the mod's keys, in the new files `src/wrecked_menu.cc` and `src/wrecked_menu.h` (`07-wrecked-menu`; each key there is a row in `gWreckedKeys`), and the tactical nuclear bomb with its item, blast wave and mushroom cloud, and the video decoder [pl_mpeg](https://github.com/phoboslab/pl_mpeg) (`08-nuclear-bomb`).
- `build.sh`: on the first run clones fallout2-ce into `build/engine/` at upstream commit `e97087b` of https://github.com/alexbatalov/fallout2-ce and applies `patches/`. Then it builds the program.
- `tools/update-patches.sh`: writes engine changes back into `patches/`.
- `cmake/mingw-w64-x86_64.cmake`: CMake toolchain for the Windows build.
- `wrecked/wrecked-fallout-2/`: what the game reads: `sprites.dat` (debris art), `crater.dat` (the bomb's crater), `explosion.dat` (its mushroom cloud), `bomb*.frm` (pictures of the bomb) and `wrecked.ini` (settings, each explained in the file).
- `wrecked/render_assets.py`: Blender script that renders the debris, puffs, craters and rubble at 8 times game size, as grey shade maps that the game colours by what blew up.
- `wrecked/pack.py`: shrinks the renders and writes `sprites.dat`. `wrecked/preview.py` draws every sprite for a quick look.
- `wrecked/bomb/`: `render.py` and `pack.py` make the pictures of the bomb, `crater.py` its crater, and `explosion.py` packs its mushroom cloud, light and sound.
- `wrecked/install.sh`: puts the Mac build into the local game folder.
- `wrecked/test_game.sh`, `wrecked/test_run.sh`, `wrecked/sheet.py`: hidden test runs, and test frames side by side.
- `wrecked/dat2.py`, `wrecked/frm.py`: read `master.dat` and FRM art.
- `wrecked/package.sh`, `wrecked/package/README.txt`: the player zips and their README.

## Building

The engine builds with CMake, as fallout2-ce does; SDL2, zlib and fpattern are downloaded and built with it. The Windows build cross-compiles on a Mac with `brew install cmake mingw-w64`.

The scripts keep the engine clone, the builds, the zips and the game in the work folder `build/`, which git ignores; `WRECKED_WORK_DIR` points them to a folder outside the repo.

```sh
# Mac (Apple Silicon and Intel) in build/build-universal, Windows in build/build-windows
./build.sh

# The two zips, in build/dist/
wrecked/package.sh
```

`./build.sh mac` or `./build.sh windows` builds only one of them; arguments starting with `-D` go to CMake. The Windows exe needs only Windows' own DLLs. `package.sh` refuses test builds.

To play the build, put the unpacked Windows version of Fallout 2 (the folder with `master.dat`, for example from `innoextract` of the GOG installer) in `build/game/`. Git ignores `build/`, so no game file can be pushed; `FALLOUT2_GAME` points the scripts to another game folder. `wrecked/install.sh` copies the Mac build there and links `wrecked/wrecked-fallout-2/` into it, so a new `sprites.dat` is live at the next start. Start `build/game/Wrecked Fallout 2.app` to play.

## Changing the engine

`build/engine/` is a plain git clone of fallout2-ce and is not part of this repository; `git -C build/engine status` lists the files the mod changes and adds, and `git -C build/engine diff HEAD` shows the changes. Edit the code there, then run `tools/update-patches.sh` to write the changes back into `patches/`. `build.sh` warns when `build/engine/` has changes that are not in `patches/` yet. If a changed file is in none of the patches, `update-patches.sh` stops; add it to `PARTS` in the script.

To move to a newer fallout2-ce: run `tools/update-patches.sh`, move `build/engine/` away, set `F2CE_REV` in `build.sh` to the new upstream commit and run `build.sh`. Patches that do not apply cleanly leave conflict markers in `build/engine/`; fix them, run `tools/update-patches.sh` and build again.

## How the mod works

- Debris takes its material from the proto of what breaks: stone, cement and dirt, wood, metal and plastic, glass, or leather (tents).
- When a wall breaks, the roof around the blast gets a hole where there is a floor under it. Wall tops over a hole and scraps of roof cut off from the rest fall. Only stone walls keep a broken foot.
- The beam sets off a blast every 0.22 s. Its blasts do 40 to 80 damage to everyone within 3 hexes and count as the player's attack. The game plays one explosion at a time: a blast during another one breaks things at once and hurts those near it once that explosion is over.
- The meteor does 100 to 200 damage to everyone within 6 hexes, up to 24 of them, breaks walls out to 6 hexes and caves in the roof. Every other explosion but an EMP breaks walls out to at least 3 hexes. The game's animation limits are raised so that a meteor's 24 targets each play their own reaction.
- Furniture that holds things (desks, lockers, bookcases, crates) breaks when it cannot be picked up, has no script or only the game's generic container script (`containr.int`), is not the car's trunk, and holds only weapons, ammo, armor, drugs and money. Broken, it goes to pieces whole: what it held drops to the ground, and the container is hidden rather than removed. Scenery with a script never breaks, except doors, which are hidden.
- Over a roof, the beam, the meteor and X hit the ground under it. `tileRoofCovers` in `src/tile.cc` checks every roof tile around the cursor, because the game's `_square_roof_intersect` misses where roof tiles overlap.
- `DESTRUCT.DAT` next to each save holds the decals and the damage masks of walls, scenery and roofs. It keeps a checksum of its `SAVE.DAT`, so a save over the slot by a program without the mod makes it ignored.

## Rebuilding the art

The Python scripts need numpy, pillow, scipy and numba, for example in a `.venv` in the repo root: `uv venv .venv && uv pip install --python .venv/bin/python -r wrecked/requirements.txt`. The renders go to `wrecked/work/`, which git ignores.

```sh
cd wrecked
/Applications/Blender.app/Contents/MacOS/Blender -b --python render_assets.py -- work/render
# or only some groups: rocks, puffs, craters, piles, materials
/Applications/Blender.app/Contents/MacOS/Blender -b --python render_assets.py -- work/render materials
../.venv/bin/python pack.py work/render wrecked-fallout-2/sprites.dat
# the bomb's crater, in the colours of the game's palette
../.venv/bin/python bomb/crater.py ../build/game/master.dat wrecked-fallout-2/crater.dat
```

## Test runs

`./build.sh test` makes the test build in `build/build-test`. `wrecked/test_run.sh NAME [VAR=value ...]` runs it hidden, without touching the mouse, on `MAP` (default `artemple.map`), and exits. Mac only.

Test runs use a copy of `build/game/` with its own saves and settings, in `~/Library/Caches/wrecked-fallout-2/game` (`WRECKED_TEST_DIR` moves it); `wrecked/test_game.sh` resets it. Frames as PNG and `log.txt` go to `destruct-NAME/` next to the copy.

Three explosions in Modoc, a save and a load, then a frag grenade at the nearest critter:

```sh
MAP=modmain.map wrecked/test_run.sh m1 DESTRUCT_TEST=23938,22133,21936 DESTRUCT_TEST_DAMAGE=80 DESTRUCT_TEST_SAVE=9
MAP=modmain.map wrecked/test_run.sh g1 DESTRUCT_TEST= DESTRUCT_TEST_THROW=25
```

Dynamite with its timer set, by the wall of the Modoc General Store. `DESTRUCT_TEST_ARM` sets off that item, armed, through the game's own explosion event, and the log shows the item's damage and whether it went off (51 is dynamite, 85 plastic explosives):

```sh
MAP=modmain.map wrecked/test_run.sh dyn1 DESTRUCT_TEST=22140 DESTRUCT_TEST_ARM=51
```

`WRECKED_TEST_SLOT` starts the test from a save of the test copy. It and `DESTRUCT_TEST_SAVE` count from 0, so 9 is the game's slot 10. `DESTRUCT_MAKE_SAVES="2=modmain.map=Modoc;3=klatrap.map=Klamath"` makes saves: it gives the player explosives, goes to each map and saves to that slot, counted from 1 as in the game. A rocket at the nearest critter, in leather armor (the tribal outfit has no art for holding a rocket launcher):

```sh
WRECKED_TEST_SLOT=2 wrecked/test_run.sh r1 DESTRUCT_TEST= DESTRUCT_TEST_THROW=13 DESTRUCT_TEST_AMMO=14 DESTRUCT_WEAR=1 DESTRUCT_TEST_FRAMES=400
```

The beam from the player's tile plus 593 tiles, dragged to plus 990; the meteor at minus 206; the meteor at screen point 150,280 (`DESTRUCT_TEST_AIM_BEAM=1` for the beam). `DESTRUCT_LIST=1` prints what stands near the player, by offset:

```sh
WRECKED_TEST_SLOT=3 wrecked/test_run.sh beam1 DESTRUCT_TEST_BEAM=+593,+990
WRECKED_TEST_SLOT=1 wrecked/test_run.sh met1 DESTRUCT_TEST_METEOR=-206
WRECKED_TEST_SLOT=3 wrecked/test_run.sh aim1 DESTRUCT_TEST_AIM=150,280
```

A nuclear bomb in Klamath with a picture every 60 frames, a save and a load, then a visit to Modoc and back; the log counts what is left each time. The comment of `destructTestNuke` in `src/main.cc` explains its other settings:

```sh
MAP=klamall.map wrecked/test_run.sh nuke1 DESTRUCT_TEST_NUKE=22521 DESTRUCT_TEST_EVERY=60 DESTRUCT_TEST_SAVE=9 DESTRUCT_TEST_VISIT=modmain.map
```

- `DESTRUCT_WEAR=1 DESTRUCT_ADD_ITEMS=14:60 DESTRUCT_RESAVE=Name`, with `WRECKED_TEST_SLOT`, puts on leather armor, adds 60 explosive rockets and saves the slot again as Name. With it, `DESTRUCT_STRENGTH=10`, `DESTRUCT_LEVEL=12` and `DESTRUCT_HP=500` raise the player's Strength, level and hit points, and `DESTRUCT_WIELD=13:14` loads a rocket launcher from the inventory's rockets and puts it in the right hand. `DESTRUCT_LIST=1` also prints the player's level, hit points, Strength, carried weight and inventory; `DESTRUCT_TEST_THROW` throws the player's own item when the inventory has one.
- `DESTRUCT_TEST_GAP=N` gives each `DESTRUCT_TEST` explosion N frames before the next one (default 150; fewer let them overlap), and `DESTRUCT_TEST_METEORS=1` drops meteors on those tiles instead.
- `DESTRUCT_TEST_CLICK=1` makes `DESTRUCT_TEST_THROW` attack as the player's click on the target does, so combat starts as in play and ends at the player's turn; with it, `DESTRUCT_TEST_SHOTS=N` attacks N times, reloading from `DESTRUCT_TEST_AMMO` when the weapon is empty.
- `DESTRUCT_TEST_VISIT=map` first takes the player to that map and back, as through exit grids, so the test runs on the map as restored from its saved state. `DESTRUCT_TEST_METEOR=critter` drops the meteor on the nearest living critter.
- `ARCH=x86_64` runs the Intel half of the test build under Rosetta; `BUILD=` runs another build folder in the work folder.

## Licence

fallout2-ce is under the Sustainable Use License ([`LICENSE.md`](LICENSE.md)), and so is this mod: it may be used, changed and shared free of charge, for non-commercial purposes. The packages also contain SDL2 and zlib (zlib licence), fpattern and pl_mpeg (MIT) and, on Windows, the MinGW-w64 runtime; their licences are in `wrecked-fallout-2/LICENSES`.

Fallout 2 is a trademark of Bethesda Softworks. This is a free fan mod, not made or endorsed by Bethesda. Neither this repository nor the packages contain files from the original game.
