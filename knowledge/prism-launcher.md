# Testing worlds with Prism Launcher

**Checked:** 2026-12-09, against Prism Launcher 12.0.0 on macOS
**Upstream:** [Prism Launcher releases](https://github.com/PrismLauncher/PrismLauncher/releases) · [packwiz-installer releases](https://github.com/packwiz/packwiz-installer/releases) · [Prism Launcher wiki](https://prismlauncher.org/wiki/) · [Data locations](https://prismlauncher.org/wiki/getting-started/data-location/)

[Prism Launcher](https://prismlauncher.org/) is a free, open-source launcher
for Java Edition on Windows, macOS (including Apple Silicon) and Linux. It is
a good way to look at converted or trimmed worlds in game, because each
**instance** is a separate Minecraft install with its own version, mods,
settings and worlds. Worlds in one instance can't be opened by accident in
another version.

## Setup

1. Install it from the [download page](https://prismlauncher.org/download/).
   On macOS, `brew install --cask prismlauncher` also works.
2. Under **Accounts**, sign in with a Microsoft account that owns Java
   Edition.
3. Create one instance per Minecraft version you need, with no mod loader
   for plain vanilla worlds. Name it after the version, e.g. `1.21.1`.

Prism downloads the Java runtime each Minecraft version needs; there is
nothing to install separately.

## Where instances and worlds live

Prism keeps everything in its data folder. **Folders → Launcher Root** opens
it.

| System | Data folder |
|---|---|
| macOS | `~/Library/Application Support/PrismLauncher` |
| Windows | `%APPDATA%\PrismLauncher` |
| Linux | `~/.local/share/PrismLauncher` |

The Flatpak and portable builds use other locations; see
[data locations](https://prismlauncher.org/wiki/getting-started/data-location/).

Inside it, each instance has its own folder:

```
instances/<instance name>/
  instance.cfg
  mmc-pack.json          Minecraft version and mod loader
  minecraft/             the game folder (".minecraft" in older instances)
    saves/               single-player worlds
    mods/  config/  logs/
```

So an instance's worlds are in:

| System | Saves folder |
|---|---|
| macOS | `~/Library/Application Support/PrismLauncher/instances/<instance>/minecraft/saves` |
| Windows | `%APPDATA%\PrismLauncher\instances\<instance>\minecraft\saves` |
| Linux | `~/.local/share/PrismLauncher/instances/<instance>/minecraft/saves` |
| Linux, Flatpak | `~/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher/instances/<instance>/minecraft/saves` |

On macOS, Finder hides `~/Library`: press **Cmd + Shift + G** in Finder and
paste the path. On Windows, paste the path into File Explorer's address bar.
Since Prism 12.0, instances can also live in other folders chosen in its
settings, so when a path doesn't exist, right-click the instance and choose
**Folder**: it opens `instances/<instance>/` wherever it is. `saves/` appears
after the instance is launched once; it can also be created by hand.

## Opening a world

1. Close the game in that instance.
2. **Copy** the world folder (the folder holding `level.dat`) into the
   instance's `minecraft/saves/`. Never move it: the game rewrites a world
   as soon as it opens it, and the copy you made is what you go back to.
3. Launch the instance; the world is under **Singleplayer**.

Use an instance of the world's own Java version, or newer only on a copy you
can throw away. A world opened in a newer version is upgraded and can't go
back. `minecraft-assistant world inspect` shows a world's version.

## What single-player shows, and what it doesn't

Single-player plays the world as its own host player, so it is the place to
check builds, chests, signs and terrain. It can't show what a server would:
each player's own inventory and which players own pets. For that, start a
disposable server on a copy of the world and join it from the instance with
**Multiplayer → Direct Connection → `localhost`**.

## Joining a server with its instance

This is the guide for players. `minecraft-assistant server export-client`
makes a Prism instance (a `.zip`) for each server; players set it up once.

1. **Drag the `.zip` onto Prism's window**, or use **Add Instance → Import**
   and pick it. The **New Instance** window opens.
2. **Fill in the window:**
   - **Name:** the server's name, such as "Family Survival". Prism suggests
     the file's name; any name works, and it's only the label in Prism's
     list.
   - **Group:** optional, a heading in Prism's sidebar for tidiness. A group
     for the servers you play on ("Servers"), or one per circle of people
     ("Family", "Friends"), keeps things findable. It changes nothing else.
     A **Testing** group is worth having for instances that aren't for
     everyday play: trying a new or changed pack before sharing it, joining
     a disposable test server, or a structure-copying workbench. Delete
     those instances when you're done, so nobody joins the wrong one later.
   - **Location:** leave it as it is.
   - **Use instance template:** leave it off. It copies a folder of your own
     default files (set in Prism's settings) into the new instance, and is
     only for people who've set one up, for example to keep their
     keybinds. If you use it, your own `options.txt` wins, so the
     online-play warning may show once.
3. Click **OK**, select the new instance, and click **Launch**.
4. **The first launch takes a while, and looks like nothing is happening.**
   Before the game starts, the instance quietly downloads Minecraft, the mod
   loader, and every mod, with no window or progress bar of its own. That
   can take a few minutes on a slow connection. Wait; don't click Launch
   again or close Prism. Later launches only check for changes, so they
   start quickly, unless the server's mods changed.
5. In the game, open **Multiplayer**: the server is already listed. Select
   it and click **Join Server**.

If the game never starts, open the instance's **Minecraft Log** in Prism:
the download step writes there what it couldn't fetch.

## Importing a server's client pack

Checked 2026-12-09 against Prism Launcher 12.0.0's source and packwiz-installer
v0.5.14 run outside Prism; not yet tried in the Prism app itself.

**Importing:** drag a `.zip` or `.mrpack` onto Prism's window, or use **Add
Instance → Import**. Prism decides what it is from the contents, not the
file name: a `modrinth.index.json` at the top makes it a Modrinth pack, and an
`instance.cfg` anywhere makes it a Prism instance, whose folder becomes the
new instance.

**An instance that updates itself** runs a step before each launch
(`PreLaunchCommand` in `instance.cfg`, with `OverrideCommands=true`).
`minecraft-assistant server export-client` uses this to run
packwiz-installer, which:

- downloads the pack's mods and files into the game folder, from a web
  address or from a folder inside the instance;
- writes a file marked `preserve` in the pack only when it's missing, so a
  player's own `options.txt` is kept;
- keeps `mmc-pack.json`'s Minecraft and loader versions in step with the
  pack. With `-g` (no window) it always does so without asking.

**Updating an `.mrpack` instance:** Prism remembers that an instance came from
a Modrinth pack. On the instance's **Modrinth** page, **Update from file**
takes a newer `.mrpack` and updates the same instance, skipping files that
haven't changed. That page can also hold an update URL, for a hosted
`.mrpack`. Files a pack carries as overrides (such as `servers.dat`) are
written again on each update.

**Joining on launch:** `JoinServerOnLaunch=true` and
`JoinServerOnLaunchAddress=host:port` in `instance.cfg` connect straight to a
server when the game starts. Minecraft Assistant doesn't set these.

## When a new version comes out

- Read the [release notes](https://github.com/PrismLauncher/PrismLauncher/releases)
  for changes to instance folders, Java handling or accounts, the parts these
  steps depend on. The launcher offers its own updates on start-up.
- New Minecraft versions need no Prism update: create a new instance and
  pick the version from the list.
- The [wiki](https://prismlauncher.org/wiki/) is the reference for anything
  not covered here.
