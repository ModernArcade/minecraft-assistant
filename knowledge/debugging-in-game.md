# Debugging what someone sees in game

**Checked:** 2026-12-01, against the Minecraft Wiki and Java Edition 1.21.1 (tried on macOS only)
**Upstream:** [Screenshot](https://minecraft.wiki/w/Screenshot) · [Debug screen](https://minecraft.wiki/w/Debug_screen) · [.minecraft folder](https://minecraft.wiki/w/.minecraft) · [Region file format](https://minecraft.wiki/w/Region_file_format)

When someone reports a problem in a world ("chunks are missing", "my chest
is empty", "the build is cut in half"), get three things: where it is, what
it looks like, and what the game logged. Then confirm the cause in the world
files before proposing a fix. The agent can do most of this itself: it can
open image files, read logs, and read the world.

## Ask for a screenshot with the debug screen

1. Have the person stand at the problem and press **F3** to open the debug
   screen. On a Mac, and some laptops, use **Fn + F3**.
2. Press **F2** (or **Fn + F2**) to save a screenshot.

The debug screen puts the facts in the picture:

| Line | Meaning |
|---|---|
| `XYZ` | Exact player position |
| `Block` | The block the player stands in |
| `Chunk: CX CY CZ [RX RZ in r.X.Z.mca]` | The chunk, the position inside its region, and the region file holding it |
| `Facing` | Which way the view points, so "the hole on the left" has a direction |
| `Targeted Block` (right side) | The block under the crosshair, with its id |

Since Java 1.21.9 each line can be turned off in the debug options menu
(**F3 + F6**), so if a line is missing, ask the person to check there.

F2 works the same on every system. The system's own screenshot tool also
works, for example when the problem is in a launcher rather than the game,
but it captures only what is on screen, so open the debug screen first:

| System | Shortcut | Saved to |
|---|---|---|
| macOS | **Cmd + Shift + 4** (area) or **Cmd + Shift + 3** (screen) | Desktop |
| Windows | **Win + Print Screen** (screen); **Win + Shift + S** (area) | `Pictures\Screenshots`; the area tool saves there on Windows 11, otherwise only to the clipboard |
| Linux | **Print Screen** on GNOME and KDE; varies by desktop | Usually `~/Pictures/Screenshots` |

## Where the screenshots and logs are

Java Edition saves screenshots as `screenshots/YYYY-MM-DD_hh.mm.ss.png` in the
game folder, next to `logs/latest.log`:

| Launcher | Game folder |
|---|---|
| Official launcher, macOS | `~/Library/Application Support/minecraft` |
| Official launcher, Windows | `%APPDATA%\.minecraft` |
| Official launcher, Linux | `~/.minecraft` |
| Prism Launcher, any system | Each instance's `minecraft/` folder ([Prism Launcher](prism-launcher.md#where-instances-and-worlds-live)) |

Bedrock Edition has no screenshot key on computers; use the system tool
above. Its worlds and logs live elsewhere and aren't covered here.

## How the agent looks for itself

The person doesn't need to send anything if the agent can reach the game
folder:

- **Screenshots:** list `screenshots/` newest first and open the latest
  images with the file reader, which shows images. Check the file times
  against when the person said they took them. If the agent can't reach the
  folder, the person can give the image's path: dragging the file into the
  terminal pastes it in most terminals on macOS, Windows and Linux.
- **Log:** `logs/latest.log` covers the current or last session; older
  sessions are gzipped beside it. Look for:
  - the `logged in with entity id ... at (x, y, z)` line, which gives where
    the player was without a screenshot;
  - `ERROR` and `WARN` lines about chunks, items, or entities. Many
    problems, such as empty converted chunks, log nothing.

Describe what the screenshot shows back to the person before relying on it,
so a misread is caught early.

## Confirm the cause in the world files

A screenshot shows the symptom; the world files show the cause.

1. **Find the chunk.** Chunk = block coordinate ÷ 16, rounded down. Region =
   chunk ÷ 32, rounded down, in `region/r.<x>.<z>.mca` (Overworld),
   `DIM-1/region/` (Nether) or `DIM1/region/` (End). The debug screen gives
   both directly.
2. **Read a copy of the world**, never the copy the game is running. The game
   rewrites chunks while the world is open, and closing it saves them again.
3. **Look at the chunk and its neighbours** with
   `minecraft-assistant world chunks <copy> --at <x> <z>`, using the X and Z
   from the debug screen. It draws a map of the area and says, for each
   chunk, whether it is stored, built, still generating, or stored with no
   blocks, and what it holds. Comparing the map with the screenshot shows
   quickly whether the files explain what the person sees. A chunk "stored,
   no blocks" in the Overworld or Nether is a hole to the void.
4. **Compare with another source when there is one**: run the same command
   on the original world (it reads Bedrock worlds too), an earlier snapshot,
   or the same world converted by a different tool.
5. **Look for items Java would delete** with `world items check <copy>`
   when the problem is missing items rather than missing land.

## Screenshots and logs are private

Screenshots and logs show world names, player names, coordinates, builds and
the computer's account name. Look at them in the session, describe the
problem in general terms, and never copy them into the project
([CLAUDE.md](../CLAUDE.md#never-capture-anything-about-the-maintainer--absolute-rule)).
