# Minecraft Modded Clients and Launchers — Tool Evaluation

**Category:** Gaming Infrastructure / Minecraft / Client Management  
**Status:** Evaluation — dated snapshot, findings as of 2026-11-30 (not updated as implementation proceeds; see [ADR-0012](../decisions/ADR-0012-living-designs-dated-evals.md))  
**Delivery scope:** [roadmap.md](../roadmap.md) · **Decisions:** [decisions/](../decisions/README.md)

## 1. Overview

Modded Minecraft requires managing game versions, Java runtimes, mod loaders, individual mods, dependencies, configuration files, and modpacks.

Although the official Minecraft Launcher supports launching modified Minecraft installations, dedicated third-party launchers provide significantly better tools for managing multiple modded environments.

A well-designed Minecraft client-management solution should allow players to maintain independent installations without creating conflicts between Minecraft versions, mods, configurations, and worlds.

### Objectives

- Simplify the installation and management of Minecraft mods.
- Support multiple independent Minecraft installations.
- Support multiple Minecraft versions simultaneously.
- Support major mod loaders.
- Install mods from multiple distribution platforms.
- Install and maintain complete modpacks.
- Support Linux, Windows, and macOS.
- Enable portable and reproducible Minecraft configurations.
- Support automated installation and configuration where practical.
- Minimize dependence on proprietary software and subscriptions.
- Simplify connecting multiple household members to modded Minecraft servers.

## 2. Terminology

Several distinct components make up a modded Minecraft environment.

| Component | Responsibility | Examples |
|---|---|---|
| Launcher | Installs, configures, manages, and launches Minecraft | Prism Launcher, ATLauncher |
| Game client | Executes Minecraft and provides gameplay | Minecraft Java Edition |
| Mod loader | Loads modifications into Minecraft | Fabric, NeoForge, Forge, Quilt |
| Mod | Adds or modifies game functionality | Sodium, Iris, WorldEdit |
| Modpack | Defines a curated collection of compatible mods and configurations | All the Mods, Fabulously Optimized |
| Mod repository | Distributes mods and modpacks | Modrinth, CurseForge |
| Modpack manager | Creates and maintains reproducible modpack definitions | packwiz |
| Specialized client | Provides a curated or customized Minecraft experience | Lunar Client, Badlion Client |

A launcher and a mod loader are not interchangeable.

Prism Launcher manages Minecraft installations, while Fabric, Forge, NeoForge, and Quilt provide the runtime mechanisms that load mods.

Similarly, Modrinth and CurseForge are distribution platforms that also offer their own launcher applications.

## 3. Evaluation Criteria

This evaluation prioritizes:

- Free and open-source licensing.
- No required subscriptions.
- Cross-platform support.
- Linux compatibility.
- Isolated Minecraft instances.
- Mod loader compatibility.
- Multiple mod repository integrations.
- Individual mod installation and management.
- Modpack installation and management.
- Import and export capabilities.
- Java runtime management.
- Portability and reproducibility.
- Command-line automation.
- Security and authentication.
- Project maturity and long-term maintainability.
- Independence from a single commercial ecosystem.

## 4. Launcher Comparison

| Tool | License / Cost | CLI | Platforms | Mod Sources | Recommendation |
|---|---|---|---|---|---|
| [Prism Launcher](https://prismlauncher.org/) | GPL-3.0 / Free | Yes | Windows, macOS, Linux | Modrinth, CurseForge, others | Best overall; preferred standard |
| [ATLauncher](https://atlauncher.com/) | GPL-3.0 / Free | Limited | Windows, macOS, Linux | Modrinth, CurseForge, ATLauncher, others | Best general-purpose alternative |
| [Modrinth App](https://modrinth.com/app) | GPL-3.0 / Free | Limited | Windows, macOS, Linux | Primarily Modrinth | Best Modrinth-native experience |
| [MultiMC](https://multimc.org/) | Apache-2.0 source / Free | Yes | Windows, macOS, Linux | Multiple modpack sources | Established lightweight alternative |
| [GDLauncher Carbon](https://gdlauncher.com/) | BSL 1.1 / Free core functionality | Not verified | Windows, macOS, Linux | Modrinth, CurseForge | Modern commercial-oriented alternative |
| [CurseForge App](https://www.curseforge.com/download/app) | Proprietary / Free with ads; optional paid benefits | Not verified | Windows, macOS, Linux | CurseForge | Best CurseForge-native compatibility |
| [FTB App](https://www.feed-the-beast.com/ftb-app) | Mixed licensing / Free with ads | Not verified | Windows, macOS, Linux | FTB, CurseForge | Preferred for FTB-specific requirements |
| [Technic Launcher](https://www.technicpack.net/download) | Open-source components / Free | Limited | Windows, macOS, Linux | Technic | Legacy and Technic-specific modpacks |
| [HMCL](https://github.com/HMCL-dev/HMCL) | GPL-3.0 / Free | Not evaluated | Windows, macOS, Linux | Multiple sources | Additional open-source alternative |
| [X Minecraft Launcher](https://github.com/Voxelum/x-minecraft-launcher) | MIT / Free | Not evaluated | Windows, macOS, Linux | Multiple sources | Advanced alternative worth evaluating |
| [Minecraft Launcher](https://www.minecraft.net/download) | Proprietary / Included | Limited | Windows, macOS, Linux | Manual installation | Vanilla and baseline troubleshooting |

All third-party launchers require an appropriate Minecraft license for legitimate full-game access.

Free launcher software does not mean Minecraft itself is free.

### Preferred Tools by Category

| Category | Preferred Tool |
|---|---|
| General-purpose Minecraft launcher | Prism Launcher |
| Open-source Minecraft launcher | Prism Launcher |
| Linux gaming workstation | Prism Launcher |
| Multiple Minecraft installations | Prism Launcher |
| Custom mod configurations | Prism Launcher |
| Household Minecraft installations | Prism Launcher |
| Modpack portability | Prism Launcher |
| Modrinth-native experience | Modrinth App |
| CurseForge-native experience | CurseForge App |
| FTB-specific modpacks | FTB App |
| General-purpose alternative | ATLauncher |
| Reproducible modpack development | packwiz |
| Vanilla compatibility testing | Official Minecraft Launcher |

## 5. Mod Loader Compatibility

| Launcher | Fabric | Forge | NeoForge | Quilt | Legacy Mod Loaders |
|---|---|---|---|---|---|
| Prism Launcher | Yes | Yes | Yes | Yes | Yes |
| ATLauncher | Yes | Yes | Yes | Yes | Varies |
| Modrinth App | Yes | Yes | Yes | Yes | Limited |
| MultiMC | Yes | Yes | Verify release | Yes | Yes |
| GDLauncher Carbon | Yes | Yes | Yes | Yes | Varies |
| CurseForge App | Yes | Yes | Yes | Varies | Varies |
| FTB App | Yes | Yes | Yes | Varies | Varies |
| Minecraft Launcher | Manual | Manual | Manual | Manual | Manual |

Compatibility depends on both the installed launcher release and the Minecraft version.

Support for a particular mod loader does not guarantee compatibility with every historical version of that loader.

## 6. Individual Launcher Evaluations

### 6.1. Prism Launcher

**Recommendation: Preferred standard launcher**

- **Website:** https://prismlauncher.org/
- **Repository:** https://github.com/PrismLauncher/PrismLauncher
- **Downloads:** https://prismlauncher.org/download/
- **Documentation:** https://prismlauncher.org/wiki/
- **License:** GPL-3.0-only
- **Implementation:** C++ and Qt
- **Platforms:** Linux, Windows, macOS
- **Interfaces:** Desktop application, CLI
- **Cost:** Free
- **Advertisements:** None

#### Overview

Prism Launcher is a community-developed Minecraft launcher descended from MultiMC through the PolyMC project.

It provides independent Minecraft instances, direct mod repository integrations, extensive configuration options, portable installation management, and support for multiple mod loaders.

Its architecture makes it particularly suitable for environments where multiple Minecraft configurations need to coexist without interfering with one another.

#### Capabilities

- Multiple isolated Minecraft instances.
- Independent Minecraft versions.
- Multiple Microsoft accounts.
- Per-instance Java configuration.
- Automatic Java runtime management on supported platforms.
- Fabric installation.
- Forge installation.
- NeoForge installation.
- Quilt installation.
- Legacy mod loader support.
- Individual mod installation.
- Mod dependency handling where supported.
- Mod updates.
- Mod enabling and disabling.
- Modrinth integration.
- CurseForge integration.
- Modpack import and installation.
- Instance duplication.
- Instance import and export.
- Instance organization through groups.
- Custom launch arguments.
- Custom environment variables.
- Pre-launch commands.
- Post-exit commands.
- Minecraft logs and crash diagnostics.
- Resource pack management.
- Shader pack management.
- World management.
- Command-line instance launching.
- Portable installation options.

#### Advantages

- Genuinely free and open-source software.
- No subscription requirements.
- No advertising.
- Independent of any single mod marketplace.
- Lightweight native desktop application.
- Excellent Linux support.
- Extensive per-instance configuration.
- Strong portability.
- Suitable for household and multi-computer installations.
- Supports custom automation workflows.
- Active community development.
- Well-documented functionality.
- Strong separation between independent Minecraft environments.
- Supports legitimate Microsoft account authentication.

#### Limitations

- Desktop interface is more technical than some consumer-oriented launchers.
- Some CurseForge projects restrict third-party downloading.
- Restricted mods may require manual downloads.
- Certain modpack platforms may impose distribution or API restrictions.
- Mod dependencies are not universally resolvable.
- Modpack exports are not necessarily complete, self-contained backups.
- CLI functionality does not provide a comprehensive headless modpack-management interface.
- Incorrect Java or memory settings can still cause compatibility problems.

#### Assessment

Prism Launcher provides the strongest overall combination of openness, flexibility, isolation, portability, cross-platform support, and ecosystem independence.

It should be adopted as the standard Minecraft launcher.

---

### 6.2. ATLauncher

**Recommendation: Primary general-purpose alternative**

- **Website:** https://atlauncher.com/
- **Repository:** https://github.com/ATLauncher/ATLauncher
- **License:** GPL-3.0
- **Implementation:** Java
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

ATLauncher is an established Minecraft launcher that originally focused on curated modpacks and subsequently expanded into a general-purpose mod-management platform.

It supports several popular mod repositories and allows users to create and maintain independent Minecraft installations.

#### Capabilities

- Custom Minecraft instances.
- Modpack installation.
- Individual mod installation.
- Modrinth integration.
- CurseForge integration.
- Technic modpack support.
- ATLauncher curated modpacks.
- Multiple mod loaders.
- Instance backups.
- Modpack import and export.
- Java configuration.
- Server package installation for supported modpacks.

#### Advantages

- Mature project.
- Open-source implementation.
- Broad modpack compatibility.
- Supports multiple repositories.
- Suitable for users migrating from other launchers.
- Useful server-related functionality.
- Cross-platform support.

#### Limitations

- Less attractive than Prism for the preferred lightweight client architecture.
- Some functionality remains dependent on third-party repository APIs.
- Comparable end-to-end automation capabilities were not established in this evaluation.
- Java-based launcher implementation may appeal less to users preferring native desktop applications.

#### Assessment

ATLauncher is a strong alternative if Prism encounters a particular modpack compatibility issue or if ATLauncher's curated packs and server-related functionality are desirable.

It does not provide sufficient advantages to justify replacing Prism as the standard.

---

### 6.3. Modrinth App

**Recommendation: Preferred Modrinth-native launcher**

- **Website:** https://modrinth.com/app
- **Repository:** https://github.com/modrinth/code
- **License:** GPL-3.0-only for the application
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

Modrinth App is the official desktop application for the Modrinth mod-distribution ecosystem.

It provides an integrated interface for discovering mods, installing modpacks, managing Minecraft instances, and updating installed content.

#### Capabilities

- Modrinth mod discovery.
- Modpack installation.
- Individual mod installation.
- Instance management.
- Mod dependency management.
- Mod updates.
- Resource pack installation.
- Shader pack installation.
- Modrinth modpack import and export.
- Multiple mod loaders.
- Account management.

#### Advantages

- Open-source application.
- Modern graphical interface.
- Excellent integration with Modrinth.
- Simplified mod discovery.
- Good experience for new Minecraft mod users.
- Cross-platform availability.
- Strong support for Modrinth's `.mrpack` format.

#### Limitations

- Primarily centered around the Modrinth ecosystem.
- Less independent of a specific mod repository than Prism.
- Some important mods remain available only through other distribution platforms.
- Advanced launcher configuration and automation may be less flexible.
- Imported third-party instances may require adjustments.

#### Assessment

Modrinth App is an excellent choice for players who primarily consume Modrinth content and prefer a modern, streamlined interface.

Prism remains preferable when repository independence and advanced instance management are important.

---

### 6.4. MultiMC

**Recommendation: Established lightweight alternative**

- **Website:** https://multimc.org/
- **Repository:** https://github.com/MultiMC/Launcher
- **License:** Apache-2.0 for launcher source
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

MultiMC pioneered the independent Minecraft instance-management model used by several subsequent launchers.

It remains a capable launcher for users who prefer a lightweight, traditional interface and direct control over Minecraft installations.

#### Capabilities

- Multiple Minecraft instances.
- Independent game directories.
- Mod loader installation.
- Modpack imports.
- Java runtime configuration.
- Instance duplication.
- Logs and crash diagnostics.
- Command-line instance launching.
- Historical Minecraft version management.

#### Advantages

- Established architecture.
- Lightweight desktop application.
- Strong instance isolation.
- Mature troubleshooting capabilities.
- Useful for legacy Minecraft configurations.

#### Limitations

- More limited modern mod-management integrations than Prism.
- Packaging, branding, API credentials, and redistribution requirements introduce considerations beyond the source-code license.
- Certain modpack installation workflows require external tools.
- Less convenient for users frequently browsing and updating individual mods.

#### Assessment

MultiMC remains a useful launcher and is historically important to the Minecraft launcher ecosystem.

Prism provides a more comprehensive implementation of the same general instance-management philosophy.

---

### 6.5. GDLauncher Carbon

**Recommendation: Modern alternative with licensing reservations**

- **Website:** https://gdlauncher.com/
- **Repository:** https://github.com/gorilla-devs/GDLauncher-Carbon
- **License:** Business Source License 1.1
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free core functionality; commercial offerings may vary

#### Overview

GDLauncher Carbon is a modern Minecraft launcher focused on usability, automated modpack installation, and integrated access to multiple mod repositories.

Carbon is a successor to the original GDLauncher and uses a substantially redesigned implementation.

#### Capabilities

- Modpack installation.
- Individual mod management.
- CurseForge integration.
- Modrinth integration.
- Instance management.
- Java runtime management.
- Mod loader installation.
- Modpack updates.
- Modern graphical interface.

#### Advantages

- Attractive and approachable interface.
- Multiple repository integrations.
- Cross-platform availability.
- Automated installation workflows.
- Suitable for users prioritizing graphical convenience.

#### Limitations

- Business Source License is not a conventional open-source license.
- Greater commercial ecosystem dependency.
- Some functionality may depend on hosted services.
- Advanced automation capabilities require further evaluation.
- Licensing differs from the original GDLauncher project.

#### Assessment

GDLauncher Carbon is technically interesting but does not align as closely with the preference for unrestricted open-source tooling and operational independence.

Prism remains the preferred solution.

---

### 6.6. CurseForge App

**Recommendation: CurseForge-specific compatibility fallback**

- **Website:** https://www.curseforge.com/download/app
- **Documentation:** https://support.curseforge.com/
- **License:** Proprietary
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free with advertising; optional paid benefits

#### Overview

CurseForge App is the official application for the CurseForge mod-distribution platform.

It provides native access to a substantial collection of Minecraft mods and modpacks.

#### Capabilities

- CurseForge modpack installation.
- Individual mod installation.
- Custom profile creation.
- Modpack updates.
- Dependency installation.
- Profile export.
- Minecraft version selection.
- Mod loader installation.

#### Advantages

- Direct access to the CurseForge ecosystem.
- Simplified installation of CurseForge-hosted modpacks.
- Can resolve certain third-party downloading restrictions encountered by alternative launchers.
- Convenient for discovering large modpacks.
- Suitable for modpacks designed specifically around CurseForge distribution.

#### Limitations

- Proprietary application.
- Advertising.
- Optional paid benefits.
- Primarily tied to the CurseForge ecosystem.
- Less suitable for repository-independent workflows.
- Limited verified command-line automation.
- Additional application and service dependencies.
- Platform-specific functionality may vary.

#### Assessment

CurseForge App should be treated as a compatibility utility rather than the standard launcher.

Install it only when a required mod or modpack cannot be conveniently obtained through Prism.

---

### 6.7. FTB App

**Recommendation: FTB-specific fallback**

- **Website:** https://www.feed-the-beast.com/ftb-app
- **Repository:** https://github.com/FTBTeam/FTB-App
- **License:** Mixed component-specific licensing
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free with advertising; commercial services may be available

#### Overview

The FTB App is the official launcher for Feed The Beast modpacks.

Feed The Beast maintains a collection of heavily curated Minecraft modpacks, particularly those focused on technology, automation, progression, and large-scale gameplay.

#### Capabilities

- FTB modpack discovery.
- FTB modpack installation.
- CurseForge modpack support.
- Modpack updates.
- Instance management.
- Modpack-specific configurations.
- Integration with FTB distribution services.

#### Advantages

- Direct compatibility with FTB-distributed modpacks.
- Simplified installation of complex curated packs.
- Useful for accessing packs subject to specific distribution arrangements.
- Official support for the FTB ecosystem.

#### Limitations

- Centered around a particular modpack ecosystem.
- Advertising.
- Not a fully independent general-purpose solution.
- Modpack portability may depend on distribution restrictions.
- Complete application licensing should not be inferred solely from its frontend repository.
- Standalone automation capabilities are limited or unverified.

#### Assessment

Use the FTB App when necessary to install or maintain an FTB-exclusive modpack.

Otherwise, prefer Prism Launcher.

---

### 6.8. Technic Launcher

**Recommendation: Legacy and ecosystem-specific compatibility**

- **Website:** https://www.technicpack.net/download
- **Repository:** https://github.com/TechnicPack/LauncherV3
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

Technic Launcher is an established Minecraft modpack launcher historically associated with packs such as Tekkit and Hexxit.

Its primary value is access to the Technic modpack ecosystem.

#### Advantages

- Established modpack ecosystem.
- Useful for historical Minecraft experiences.
- Simplified installation of Technic-distributed packs.
- Cross-platform availability.

#### Limitations

- Less suitable for general-purpose individual mod management.
- Primarily focused on Technic modpacks.
- More limited modern multi-repository workflows.
- Many Technic packs can already be imported or installed through alternative launchers.

#### Assessment

Retain as an optional compatibility launcher for Technic-specific requirements.

---

### 6.9. HMCL

**Recommendation: Additional open-source alternative**

- **Website:** https://hmcl.huangyuhui.net/
- **Repository:** https://github.com/HMCL-dev/HMCL
- **License:** GPL-3.0
- **Implementation:** Java
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

Hello Minecraft! Launcher, commonly abbreviated HMCL, is an established open-source Minecraft launcher with broad configuration and mod-management capabilities.

#### Advantages

- Open-source implementation.
- Cross-platform compatibility.
- Support for multiple Minecraft configurations.
- Mod loader installation.
- Download and repository integrations.
- Extensive configuration capabilities.

#### Limitations

- Documentation and community resources may be less accessible to English-speaking users.
- Automation and portability were not evaluated in depth.
- Does not provide a compelling reason to replace Prism in the preferred environment.

#### Assessment

HMCL is a legitimate open-source alternative worth considering when evaluating launcher compatibility or alternative implementations.

---

### 6.10. X Minecraft Launcher

**Recommendation: Advanced alternative worth monitoring**

- **Website:** https://xmcl.app/
- **Repository:** https://github.com/Voxelum/x-minecraft-launcher
- **License:** MIT
- **Platforms:** Windows, macOS, Linux
- **Cost:** Free

#### Overview

X Minecraft Launcher is a modern open-source launcher with an emphasis on instance management, resource reuse, and integrated mod-management capabilities.

#### Advantages

- Permissive open-source license.
- Cross-platform support.
- Integrated mod management.
- Multiple repository integrations.
- Modern interface.
- Resource-sharing architecture intended to reduce duplicated storage.
- Useful for maintaining numerous Minecraft installations.

#### Limitations

- More complex architecture.
- Less established within the preferred workflow than Prism.
- Automation, migration fidelity, and resource-sharing behavior require independent testing.

#### Assessment

X Minecraft Launcher is worth monitoring, particularly for environments containing large numbers of Minecraft instances where storage efficiency becomes important.

Prism remains the preferred standard.

---

### 6.11. Official Minecraft Launcher

**Recommendation: Baseline compatibility and troubleshooting**

- **Website:** https://www.minecraft.net/download
- **License:** Proprietary
- **Platforms:** Windows, macOS, Linux
- **Cost:** Included with Minecraft access

#### Overview

The official Minecraft Launcher is the baseline launcher provided by Mojang and Microsoft.

It supports multiple game installations and manually installed mod loaders but lacks the comprehensive mod-management functionality of dedicated third-party launchers.

#### Advantages

- Officially supported.
- Direct integration with Microsoft accounts.
- Appropriate for vanilla Minecraft.
- Useful for isolating third-party launcher issues.
- Windows distribution can provide access to Bedrock Edition as well as Java Edition.

#### Limitations

- No comprehensive integrated individual mod browser.
- No comprehensive modpack-management system.
- Mod loader installation is typically external.
- More manual instance configuration.
- Less convenient for maintaining many modded environments.
- Limited reproducibility and automation capabilities.

#### Assessment

Retain the official launcher as a troubleshooting baseline and for official Minecraft functionality not provided by third-party launchers.

It should not be the standard launcher for modded Java Edition.

## 7. Specialized Minecraft Clients

Specialized Minecraft clients should be evaluated separately from general-purpose modded launchers.

| Client | Primary Purpose | Recommendation |
|---|---|---|
| Lunar Client | PvP, performance, curated modifications | Optional for competitive gameplay |
| Badlion Client | PvP and curated gameplay enhancements | Optional |
| Feather Client | Customized Minecraft client experience | Evaluate for specific requirements |
| LabyMod | Multiplayer enhancements and customization | Optional |

These clients generally prioritize a curated gameplay experience rather than unrestricted, reproducible management of arbitrary Minecraft modpacks.

Some include proprietary components, premium cosmetics, subscriptions, or service dependencies.

They may be appropriate for specific gameplay communities but should not replace Prism Launcher as the general-purpose standard.

## 8. Minecraft Mod Loaders

Selecting the appropriate mod loader is independent of selecting a launcher.

### Mod Loader Comparison

| Mod Loader | License | Primary Strength | Recommendation |
|---|---|---|---|
| [Fabric](https://fabricmc.net/) | Apache-2.0 loader | Lightweight, performance, client-side enhancements | Preferred for custom lightweight installations |
| [NeoForge](https://neoforged.net/) | LGPL-2.1 loader | Modern content-heavy modding | Preferred for supported modern content-heavy packs |
| [Forge](https://minecraftforge.net/) | LGPL-2.1 | Established mod ecosystem | Use for Forge-dependent packs |
| [Quilt](https://quiltmc.org/) | Open-source, component-specific | Fabric-related alternative ecosystem | Use when specifically required |
| Vanilla | Proprietary Minecraft game | No modifications | Compatibility and troubleshooting baseline |

### 8.1. Fabric

Fabric is a lightweight mod loader commonly used for performance improvements, quality-of-life enhancements, client-side modifications, and rapidly updated Minecraft installations.

Examples of mods commonly associated with the Fabric ecosystem include:

- Sodium.
- Lithium.
- Iris.
- Mod Menu.
- Litematica.
- MiniHUD.
- Xaero's Minimap.
- WorldEdit.

Many of these mods also support other loaders, depending on the release.

**Recommendation:** Use Fabric as the default for lightweight custom Minecraft clients when all required mods are available.

### 8.2. NeoForge

NeoForge is a continuation and evolution of the Forge-related modding ecosystem.

It is particularly relevant for modern Minecraft modpacks containing substantial gameplay additions.

Typical use cases include:

- Industrial automation.
- Technology mods.
- Magic systems.
- New dimensions.
- Expanded crafting systems.
- Large progression-oriented modpacks.

**Recommendation:** Prefer NeoForge for modern content-heavy installations when the required mods support it.

### 8.3. Forge

Forge is one of the longest-established Minecraft mod loaders and remains essential for many popular historical and contemporary modpacks.

**Recommendation:** Use Forge when required by the selected Minecraft version or modpack.

### 8.4. Quilt

Quilt is a Fabric-related mod loader and development ecosystem.

Compatibility with Fabric mods can vary, and Quilt-specific dependencies may be required.

**Recommendation:** Select Quilt only when there is a specific compatibility or mod requirement.

### Mod Loader Selection Principles

- Select the desired Minecraft version first.
- Identify required mods.
- Determine which mod loader supports all required mods.
- Pin the mod loader version.
- Do not assume Forge and NeoForge mods are interchangeable.
- Do not assume Fabric and Quilt compatibility is universal.
- Maintain separate instances when incompatible loaders are required.

## 9. Mod Distribution Platforms

| Platform | Primary Purpose | Recommendation |
|---|---|---|
| [Modrinth](https://modrinth.com/) | Mods, modpacks, shaders, resource packs | Preferred default repository |
| [CurseForge](https://www.curseforge.com/minecraft) | Large established mod and modpack ecosystem | Primary complementary repository |
| [GitHub](https://github.com/) | Source code and upstream releases | Use for trusted upstream projects |
| [Feed The Beast](https://www.feed-the-beast.com/) | Curated modpacks | Use for FTB-specific packs |
| [Technic](https://www.technicpack.net/) | Curated and community modpacks | Use for Technic-specific packs |

### Preferred Repository Policy

1. Search Modrinth first.
2. Search CurseForge if the required mod is unavailable.
3. Use official project repositories for upstream releases when necessary.
4. Avoid unofficial mod redistribution websites.
5. Record the source of manually installed mods.
6. Pin known working versions.
7. Respect individual mod redistribution licenses.

Modrinth is preferred for its modern metadata, API, open-source ecosystem, and portable modpack format.

CurseForge remains essential because many popular mods and modpacks are distributed through its platform.

## 10. Prism Launcher Installation

### Linux

Prism Launcher is available through distribution-specific packages and Flatpak.

#### Flatpak

```bash
flatpak install flathub \
  org.prismlauncher.PrismLauncher
```

Launch Prism:

```bash
flatpak run org.prismlauncher.PrismLauncher
```

Flatpak provides a relatively consistent installation method across Linux distributions.

Native packages may provide simpler integration with external filesystems, scripts, and locally installed Java runtimes.

### macOS

Prism Launcher is available through its official downloads page and Homebrew.

```bash
brew install --cask prism-launcher
```

### Windows

Download the official Windows installer or portable distribution:

https://prismlauncher.org/download/

The portable distribution is useful when maintaining self-contained launcher environments.

### Initial Configuration

1. Install Prism Launcher.
2. Launch the application.
3. Configure the preferred language.
4. Authenticate using a legitimate Microsoft account.
5. Configure Java runtime management.
6. Configure default memory settings.
7. Configure the instance-storage directory if necessary.
8. Create a baseline vanilla instance.
9. Create the desired modded instances.
10. Validate Minecraft startup.

## 11. Minecraft Instance Management

An instance represents an independent Minecraft installation.

Each instance can have its own:

- Minecraft version.
- Mod loader.
- Mod loader version.
- Mod collection.
- Mod versions.
- Configuration files.
- Resource packs.
- Shader packs.
- Saved worlds.
- Server list.
- Java runtime.
- JVM arguments.
- Memory allocation.
- Launch commands.
- Game settings.
- Logs and crash reports.

### Example Instance Organization

```text
Minecraft Instances
├── Vanilla
│   ├── Vanilla - Current
│   └── Vanilla - Legacy
├── Survival
│   ├── Family Survival
│   └── Personal Survival
├── Creative
│   ├── Creative Building
│   └── WorldEdit Workshop
├── Performance
│   └── Fabric Optimized
├── Modpacks
│   ├── Technology
│   ├── Adventure
│   └── All the Mods
├── Development
│   ├── Fabric Testing
│   └── NeoForge Testing
└── Archive
    └── Historical Worlds
```

### Benefits of Instance Isolation

- Prevents mod conflicts between unrelated environments.
- Allows independent upgrades.
- Preserves historical Minecraft configurations.
- Supports different Java versions.
- Allows experimental configurations without affecting stable installations.
- Simplifies rollback.
- Enables multiple household members to use standardized configurations.
- Makes troubleshooting more predictable.

### Instance Isolation vs. Security Isolation

Independent Minecraft instances provide configuration and filesystem separation.

They do not provide a security sandbox.

Minecraft mods execute Java code with the permissions of the Minecraft process and may be capable of accessing files outside their own instance directories.

## 12. Creating a Modded Instance

### Creating a Custom Fabric Instance

1. Open Prism Launcher.
2. Select **Add Instance**.
3. Enter an instance name.
4. Select the desired Minecraft version.
5. Select Fabric as the mod loader.
6. Select a compatible Fabric Loader version.
7. Create the instance.
8. Open **Edit Instance**.
9. Select the Mods section.
10. Select **Download Mods**.
11. Choose Modrinth or CurseForge.
12. Install the required mods.
13. Install required dependencies.
14. Launch Minecraft.
15. Review logs and validate functionality.

### Creating an Instance from a Modpack

1. Select **Add Instance**.
2. Select the desired modpack distribution platform.
3. Search for the modpack.
4. Select a specific modpack version.
5. Install the instance.
6. Download any restricted files manually if required.
7. Launch the instance.
8. Validate that the modpack loads successfully.

### Instance Naming Convention

Use descriptive instance names that identify purpose and compatibility.

Examples:

```text
Family Survival - 1.21.4 - Fabric
Creative Workshop - 1.21.4 - Fabric
Technology Pack - 1.21.1 - NeoForge
Legacy Survival - 1.12.2 - Forge
```

For managed deployments, distinguish stable and experimental instances:

```text
Family Survival - Stable
Family Survival - Testing
Family Survival - Previous
```

## 13. Recommended Baseline Client Configurations

### 13.1. Vanilla-Compatible Performance Client

Purpose: Connect to ordinary Java servers while improving client performance and usability.

| Mod | Responsibility |
|---|---|
| Sodium | Rendering performance |
| Lithium | Game logic optimization |
| FerriteCore | Memory optimization |
| ImmediatelyFast | Rendering optimizations |
| Entity Culling | Avoid unnecessary entity rendering |
| Iris | Shader support |
| Mod Menu | Mod configuration interface |
| AppleSkin | Food and saturation information |
| Xaero's Minimap | Navigation |
| Xaero's World Map | World-map visualization |
| Jade | Block and entity information where supported |

Recommended loader: Fabric.

Only install versions compatible with the selected Minecraft release. Some servers restrict minimaps, entity information, or other client-side enhancements.

### 13.2. Creative Building Client

Purpose: Create, edit, preserve, and migrate Minecraft buildings.

| Mod | Responsibility |
|---|---|
| WorldEdit | Region editing and schematic migration |
| Litematica | Structure previews and reusable building schematics |
| MiniHUD | Coordinate and structure visualization |
| MaLiLib | Required library for supported building mods |
| Tweakeroo | Building and gameplay utilities |
| Sodium | Rendering performance |
| Iris | Shader support |
| Mod Menu | Configuration management |

Recommended loader: Fabric, where compatible.

WorldEdit operations on multiplayer servers require appropriate server-side installation and permissions.

### 13.3. Family Survival Client

Purpose: Provide a consistent experience across household Minecraft installations.

Potential capabilities:

- Improved rendering performance.
- Improved accessibility.
- Shared server configuration.
- Navigation assistance.
- Inventory-management improvements.
- Recipe discovery.
- Optional voice communication.
- Consistent resource packs.
- Optional controller support.

Recommended approach:

- Keep the mod list relatively small.
- Prefer stable releases.
- Maintain a single approved modpack definition.
- Avoid unnecessary experimental modifications.
- Test updates before distributing them to other players.

## 14. Prebuilt Modpacks

A prebuilt modpack can provide a stronger baseline than individually selecting and testing numerous mods.

| Modpack | Primary Purpose | Recommended Use |
|---|---|---|
| [Fabulously Optimized](https://modrinth.com/modpack/fabulously-optimized) | Performance and client enhancements | Preferred general-purpose performance baseline |
| [Simply Optimized](https://modrinth.com/modpack/simply-optimized) | Minimal performance-focused configuration | Lean performance baseline |
| [Adrenaline](https://modrinth.com/modpack/adrenaline) | Performance optimization | Alternative performance baseline |
| [Additive](https://modrinth.com/modpack/additive) | Performance and quality-of-life features | Lightweight enhanced client |
| All the Mods | Large content-heavy modpacks | Technology and expanded gameplay |
| Better MC | Adventure and expanded vanilla-style gameplay | Exploration-oriented gameplay |

### Recommendation

Use Fabulously Optimized as the initial baseline for a general-purpose enhanced Minecraft client.

Create a separate instance for creative building tools, heavy gameplay modifications, and experimental mod configurations.

Avoid installing large numbers of performance mods indiscriminately. Well-maintained optimization packs already account for many interactions and incompatibilities.

## 15. Client-Side and Server-Side Mods

Understanding mod deployment requirements is essential when operating multiplayer Minecraft servers.

### Mod Categories

| Category | Client Installation | Server Installation | Examples |
|---|---|---|---|
| Client-only | Required | Not required | Sodium, Iris, Litematica |
| Server-only | Not required | Required | Certain server optimization and administration mods |
| Both sides | Required | Required | Most mods adding new blocks or items |
| Optional both sides | Optional or required depending on features | Optional or required depending on features | Certain information, optimization, and communication mods |

### Client-Only Mods

Client-only mods change rendering, user interfaces, controls, accessibility, or other local gameplay functionality.

A client containing only compatible client-side modifications can often connect to a vanilla Minecraft server.

### Server-Side Mods

Server-side mods alter server behavior without necessarily requiring corresponding client modifications.

Examples include certain:

- Performance optimizations.
- Administrative utilities.
- Backup tools.
- Terrain-generation utilities.
- Permission systems.

### Shared Mods

Mods that introduce new blocks, items, entities, dimensions, or network protocols frequently require compatible installations on both the client and server.

### Compatibility Principles

- Keep the Minecraft version compatible with the server.
- Match required mod loader versions.
- Match required shared mod versions.
- Do not install client-only rendering mods on dedicated servers.
- Do not assume every mod is compatible with both environments.
- Validate connection and gameplay before distributing client updates.

## 16. Java Runtime Management

Different Minecraft versions require different Java runtime versions.

| Minecraft Version | Typical Java Runtime |
|---|---|
| 1.16.5 and earlier | Java 8 |
| 1.17 | Java 16 |
| 1.18 through 1.20.4 | Java 17 |
| 1.20.5 through 1.21.x | Java 21 for applicable releases |
| Newer releases | Use the runtime required by that specific release |

Individual modpacks may impose additional Java constraints.

Prism Launcher can manage independent Java configurations for each instance, avoiding the need to maintain one global Java runtime for all Minecraft installations.

### Recommended Policy

- Enable automatic Java detection and management where supported.
- Use the runtime recommended by the Minecraft version and mod loader.
- Avoid forcing a newer Java version onto legacy modpacks.
- Record the Java version for managed configurations.
- Prefer established OpenJDK distributions when manually installing Java.

Potential Java distributions include Eclipse Temurin, Azul Zulu, and distribution-provided OpenJDK packages.

## 17. Memory Allocation

Allocating excessive memory to Minecraft does not necessarily improve performance.

Memory requirements depend on the Minecraft version, mod count, resource packs, shaders, render distance, and available system memory.

### Recommended Starting Allocations

| Client Configuration | Suggested Maximum Java Heap |
|---|---:|
| Vanilla Minecraft | 2–4 GB |
| Lightweight performance client | 4 GB |
| Moderate mod collection | 4–6 GB |
| Creative building client | 6–8 GB |
| Large content-heavy modpack | 8–12 GB |
| Exceptionally large modpack | 12–16 GB when justified |

### Configuration by System Memory

| System RAM | Suggested Minecraft Heap |
|---|---:|
| 8 GB | 3–4 GB |
| 16 GB | 4–8 GB |
| 32 GB | 6–12 GB |
| 64 GB | 8–16 GB when needed |

These values are starting points rather than universal requirements.

The operating system, graphics subsystem, launcher, native Java allocations, and other applications require additional memory outside the configured Java heap.

Increase memory only when monitoring or observed behavior indicates a need.

## 18. Instance Portability and Modpack Formats

### Format Comparison

| Format | Extension | Purpose |
|---|---|---|
| Modrinth Modpack | `.mrpack` | Portable modpack distribution |
| CurseForge Modpack | `.zip` | CurseForge manifest-based distribution |
| Prism/MultiMC Instance | `.zip` | Launcher-specific instance transfer |
| packwiz | TOML files and directory structure | Version-controlled modpack management |
| Full Instance Backup | Archive or directory | Complete environment preservation |

### Modrinth Modpack Format

The `.mrpack` format contains a manifest identifying downloadable dependencies and optional override files.

It is appropriate for distributing a reproducible mod configuration without necessarily embedding every mod JAR.

### CurseForge Modpack Format

CurseForge modpacks typically include a manifest identifying project and file versions together with configuration overrides.

Installation depends on the availability and distribution permissions of referenced files.

### Prism Instance Export

Prism Launcher supports exporting instances and importing compatible archives.

Exported content depends on the selected format and export settings.

This is useful for:

- Moving instances between computers.
- Sharing configurations with household members.
- Preserving known working environments.
- Maintaining test and production configurations.
- Creating portable releases.

### Complete Instance Backup

A complete backup should preserve all required instance data, including files that cannot be reconstructed through repository downloads.

This is distinct from a manifest-based modpack export.

### Recommended Formats

| Requirement | Preferred Format |
|---|---|
| Share a modpack | `.mrpack` |
| Transfer a Prism installation | Prism instance archive |
| Version-control a modpack | packwiz |
| Preserve an exact historical environment | Complete instance backup |
| Preserve individual saved worlds | Independent world backup |

## 19. Command-Line Automation

Prism Launcher provides a documented command-line interface.

Documentation:

https://prismlauncher.org/wiki/getting-started/command-line-interface/

### Display Available Options

```bash
prismlauncher --help
```

### Launch an Existing Instance

```bash
prismlauncher --launch "Family Survival"
```

Depending on the version and configuration, the internal instance identifier may be required rather than the displayed name.

### Import an Instance

```bash
prismlauncher --import ./family-survival.zip
```

### Specify a Launcher Data Directory

```bash
prismlauncher --dir /srv/minecraft/prism
```

### Flatpak Execution

```bash
flatpak run org.prismlauncher.PrismLauncher \
  --launch "Family Survival"
```

### Automation Limitations

Prism's CLI is primarily intended to control the launcher, import instances, and initiate launches.

It should not be treated as a complete declarative modpack-management CLI or a dedicated Minecraft server runtime.

For comprehensive unattended modpack management, combine Prism with packwiz or another suitable package-management tool.

## 20. Prism Launcher Lifecycle Hooks

Prism supports custom commands associated with instance execution.

Documentation:

https://prismlauncher.org/wiki/help-pages/custom-commands/

| Hook | Purpose |
|---|---|
| Pre-launch command | Executes before Minecraft starts |
| Wrapper command | Wraps the Minecraft launch process |
| Post-exit command | Executes after Minecraft exits |

### Potential Pre-Launch Operations

- Synchronize approved modpack files.
- Validate required configurations.
- Check modpack versions.
- Download approved updates.
- Validate file checksums.
- Generate server configuration.
- Check available disk space.
- Run environment-specific initialization.

### Potential Post-Exit Operations

- Back up local worlds.
- Archive logs.
- Synchronize permitted configuration changes.
- Collect troubleshooting information.
- Clean temporary files.

### Example Hook Configuration

Pre-launch:

```bash
/home/user/minecraft/scripts/pre-launch.sh
```

Post-exit:

```bash
/home/user/minecraft/scripts/post-exit.sh
```

Prism exposes environment variables describing the instance and launch environment.

Scripts should use those variables where appropriate rather than hardcoding instance-specific paths.

### Operational Considerations

- Avoid unreviewed scripts.
- Treat imported launcher configurations as potentially executable content.
- Ensure failed synchronization does not silently produce incompatible instances.
- Do not overwrite saved worlds during configuration updates.
- Use atomic file replacement where practical.
- Log synchronization and validation results.
- Keep authentication credentials out of scripts and repositories.

## 21. Reproducible Modpack Management with packwiz

**Recommendation: Preferred companion tool for Prism Launcher**

- **Website:** https://packwiz.infra.link/
- **Repository:** https://github.com/packwiz/packwiz
- **Implementation:** Go
- **Interfaces:** Standalone CLI
- **Cost:** Free and open source

### Overview

packwiz is a command-line application designed for creating, maintaining, and distributing Minecraft modpacks.

Unlike conventional modpack management, packwiz records mod dependencies and associated files in a Git-friendly metadata format.

It complements Prism Launcher rather than replacing it.

### Capabilities

- Initialize modpack definitions.
- Record Minecraft versions.
- Record mod loader versions.
- Install Modrinth mods.
- Install CurseForge mods.
- Pin mod versions.
- Track file hashes.
- Manage configuration files.
- Update mods.
- Export Modrinth modpacks.
- Export CurseForge modpacks.
- Distribute modpack definitions.
- Support automated client and server installation through its installer ecosystem.
- Distinguish client-only, server-only, and shared files.

### Example Commands

Initialize a pack:

```bash
packwiz init
```

Install mods from Modrinth:

```bash
packwiz modrinth install sodium
packwiz modrinth install lithium
packwiz modrinth install iris
```

Install a mod from CurseForge:

```bash
packwiz curseforge install MOD_SLUG
```

Refresh the index after modifying configuration files:

```bash
packwiz refresh
```

Export a Modrinth modpack:

```bash
packwiz modrinth export
```

Export a CurseForge modpack:

```bash
packwiz curseforge export
```

Serve a local pack definition for development:

```bash
packwiz serve
```

### Advantages

- Git-friendly metadata.
- Repeatable modpack creation.
- Version-controlled configuration.
- Multiple mod repository integrations.
- Explicit dependency and file tracking.
- Useful for automated infrastructure.
- Supports distributing consistent environments across multiple computers.
- Reduces the need to manually maintain each Prism installation.

### Limitations

- Requires command-line knowledge.
- Does not replace a game launcher.
- Dependency availability still depends on upstream distribution policies.
- Restricted files may require additional handling.
- Automated updates must be tested before deployment.
- Manifest-based distribution does not guarantee indefinite availability of upstream files.

### Recommended Architecture

```text
Git Repository
     |
     v
packwiz Modpack Definition
     |
     v
Versioned Modpack Release
     |
     +--------------------------+
     |                          |
     v                          v
Prism Launcher             Minecraft Server
Client Installation        Server Installation
     |                          |
     v                          v
Modded Minecraft Client    Compatible Game Server
```

The Git repository defines the approved configuration.

Prism provides the client execution environment.

The Minecraft server runs its own separately managed server runtime.

## 22. Household Minecraft Client Management

For a household containing multiple Minecraft players and computers, individually configuring every client creates unnecessary administrative overhead.

A centralized modpack-management approach is preferable.

### Design Objectives

- Consistent client configurations.
- Predictable server compatibility.
- Simple installation on new computers.
- Individual Microsoft account authentication.
- Shared approved mod versions.
- Independently preserved player settings.
- Controlled updates.
- Easy rollback.
- Minimal manual maintenance.

### Recommended Architecture

```text
                Modrinth
                    |
                CurseForge
                    |
                    v
          Central Modpack Repository
                Git + packwiz
                    |
                    v
             Approved Release
                    |
          +---------+---------+
          |         |         |
          v         v         v
       Desktop    Laptop   Family PC
        Prism      Prism      Prism
          |         |         |
          +---------+---------+
                    |
                    v
           Minecraft Java Server
```

### Configuration Ownership

| Configuration | Recommended Owner |
|---|---|
| Minecraft version | Shared modpack |
| Mod loader | Shared modpack |
| Required mods | Shared modpack |
| Required mod versions | Shared modpack |
| Shared gameplay settings | Shared modpack |
| Server compatibility settings | Shared modpack |
| Server connection information | Shared or per-instance |
| Resource packs | Shared or optional |
| Shader preferences | Individual player |
| Graphics settings | Individual computer |
| Key bindings | Individual player |
| Accessibility settings | Individual player |
| Java memory allocation | Individual computer |
| Microsoft account | Individual player |
| Authentication credentials | Local launcher only |

### Update Workflow

1. Update the central modpack definition.
2. Create a testing instance.
3. Test Minecraft startup.
4. Test connection to the server.
5. Validate relevant gameplay functionality.
6. Publish an approved modpack release.
7. Synchronize or import the release on client computers.
8. Preserve the previous working version.
9. Update the server where required.
10. Record the deployed client and server versions.

The objective is to prevent configuration drift without overwriting legitimate player-specific preferences.

## 23. Storage and Backup Strategy

### Prism Data Locations

Typical default launcher data directories are:

| Platform | Data Directory |
|---|---|
| Linux native | `~/.local/share/PrismLauncher/` |
| Linux Flatpak | `~/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher/` |
| Windows | `%APPDATA%\PrismLauncher\` |
| macOS | `~/Library/Application Support/PrismLauncher/` |

Portable installations and customized configurations may use different locations.

Official documentation:

https://prismlauncher.org/wiki/getting-started/data-location/

### Example Data Organization

```text
PrismLauncher/
├── instances/
│   ├── Family-Survival/
│   ├── Creative-Workshop/
│   └── Performance-Testing/
├── assets/
├── libraries/
├── java/
├── icons/
└── launcher configuration files
```

### Storage Classification

| Data | Recommended Storage |
|---|---|
| Modpack definitions | Git |
| Mod version manifests | Git |
| Shared configuration | Git |
| Launcher scripts | Git |
| Release archives | NAS or artifact storage |
| Downloaded mods | Local disk or managed archive |
| Minecraft assets | Local cache |
| Java runtimes | Local disk |
| Active instances | Local SSD |
| Saved worlds | Local SSD with NAS backups |
| Archived worlds | NAS |
| Crash logs | Local storage or centralized troubleshooting |
| Credentials | Local protected launcher storage |

### NAS Considerations

Although Minecraft instances can potentially be stored on network-mounted storage, local SSD storage is preferable for active gameplay.

Minecraft performs numerous file operations involving mods, libraries, assets, world data, and configuration files.

Network storage can introduce:

- Increased startup latency.
- Poor small-file performance.
- Filesystem compatibility issues.
- Concurrent modification risks.
- Unexpected failures during network outages.
- Cross-platform permission inconsistencies.

The preferred design is:

**Central configuration and backups on NAS; active Minecraft installations on local SSD storage.**

Avoid opening the same writable Minecraft instance or saved world simultaneously from multiple computers.

## 24. Repository Placement

An earlier draft proposed a separate `minecraft-client-management/` repository here. It is superseded by the two-repository model ([ADR-0002](../decisions/ADR-0002-two-repositories.md)):

- **`minecraft-assistant`** holds launcher documentation and knowledge, scripts (install, update, validate, lifecycle hooks), Agent Skills and tests. See [architecture §23](../design/system-architecture.md#23-implementation-structure).
- **The user's worlds repository** holds each server's packwiz modpack, shared configuration and client launcher metadata, one folder per server. See [architecture §24](../design/system-architecture.md#24-worlds-repository-contract) and [ADR-0009](../decisions/ADR-0009-worlds-repository-layout.md).

The data classification below still applies.

### Version-Controlled Data

- Modpack definitions.
- Mod metadata.
- Approved mod versions.
- Shared configuration files.
- Resource pack references.
- Launcher installation scripts.
- Validation scripts.
- Platform-specific configuration templates.
- Release documentation.

### Excluded Data

- Authentication credentials.
- Account tokens.
- Personally identifiable account data.
- Downloaded Minecraft binaries.
- Java runtimes.
- Large mod caches.
- Active saved worlds.
- Shader caches.
- Crash dumps.
- Machine-specific settings unless explicitly templated.

## 25. Modpack Release Management

Modpacks should be treated as versioned software releases.

### Example Release Identifiers

```text
family-survival-v1.0.0
family-survival-v1.1.0
family-survival-v1.1.1
creative-workshop-v2.0.0
```

### Suggested Versioning Policy

| Release Type | Purpose |
|---|---|
| Major | Minecraft version change, loader migration, or major compatibility break |
| Minor | New mods, significant functionality, compatible changes |
| Patch | Bug fixes, configuration corrections, dependency updates |

### Release Channels

| Channel | Purpose |
|---|---|
| Stable | Approved household or production configuration |
| Testing | Candidate updates awaiting validation |
| Experimental | New mods and unverified combinations |
| Archive | Historical known-working configurations |

### Release Metadata

Each modpack release should record:

- Modpack name.
- Modpack version.
- Minecraft version.
- Mod loader.
- Mod loader version.
- Required Java version.
- Required shared mods.
- Client-only mods.
- Server-only mods.
- File checksums.
- Compatible server versions.
- Release notes.
- Known issues.
- Validation status.

Avoid automatically upgrading stable installations to the latest upstream mod versions without compatibility testing.

## 26. Security Considerations

Minecraft mods are executable software.

Installing a mod effectively allows third-party Java code to execute within the user's Minecraft process.

### Trusted Software Sources

Prefer:

- Modrinth.
- CurseForge.
- Official project repositories.
- Official project websites.
- Verified upstream releases.

Avoid:

- Unofficial mod mirrors.
- Repackaged launchers.
- Unknown executable installers.
- Pirated Minecraft distributions.
- Download sites impersonating legitimate projects.
- Unreviewed custom launcher scripts.

### Launcher Authentication

Use legitimate Microsoft account authentication.

Each player should authenticate individually rather than sharing launcher account files.

Authentication tokens should never be:

- Stored in Git.
- Included in modpack releases.
- Shared across household computers.
- Included in public troubleshooting logs.
- Embedded in deployment scripts.

### Mod Security Practices

- Verify that the mod originates from the intended project.
- Review dependencies.
- Prefer established maintainers.
- Pin known working versions.
- Retain file hashes.
- Review updates before deployment.
- Run Minecraft without administrative privileges.
- Keep Java and launcher software updated.
- Maintain independent backups.
- Consider dedicated operating-system accounts for higher-risk experimental environments.

Open-source launchers provide transparency but do not automatically make downloaded mods trustworthy.

## 27. Troubleshooting

| Symptom | Likely Cause | Recommended Action |
|---|---|---|
| Minecraft immediately crashes | Incompatible mod or Java version | Inspect launcher logs and crash report |
| Missing dependency error | Required library mod absent | Install compatible dependency |
| Mod fails to load | Incorrect Minecraft version or loader | Verify compatibility |
| Server connection rejected | Client/server mismatch | Compare required versions and mod manifests |
| Low frame rate | Rendering load, shaders, or mod conflicts | Test without shaders and review performance settings |
| Out-of-memory error | Insufficient heap or memory-intensive configuration | Review memory usage and allocate appropriately |
| Long garbage-collection pauses | Heap pressure or inappropriate JVM settings | Review allocation and remove unnecessary overrides |
| Modpack import fails | Restricted or unavailable downloads | Obtain files from official distribution sources |
| World fails after update | Incompatible world or mod changes | Restore backup and previous configuration |
| Launcher cannot authenticate | Account or service issue | Reauthenticate through legitimate Microsoft flow |
| Flatpak cannot access files | Filesystem permissions | Configure narrowly scoped access or use native package |

### Diagnostic Workflow

1. Verify the Minecraft version.
2. Verify the Java runtime.
3. Verify the mod loader and its version.
4. Review missing dependencies.
5. Inspect the Minecraft log.
6. Inspect the crash report.
7. Disable recently added mods.
8. Reproduce the issue in a duplicated instance.
9. Compare against a known working configuration.
10. Test an unmodified instance when necessary.

Do not troubleshoot by repeatedly modifying the only working instance.

Duplicate the instance and reproduce the issue in the duplicate.

## 28. Recommended Technology Stack

| Responsibility | Preferred Tool |
|---|---|
| Minecraft Java launcher | Prism Launcher |
| Primary mod repository | Modrinth |
| Complementary mod repository | CurseForge |
| Lightweight mod loader | Fabric |
| Modern content-heavy mod loader | NeoForge |
| Legacy and compatibility mod loader | Forge |
| General performance baseline | Fabulously Optimized |
| Rendering optimization | Sodium |
| Shader support | Iris |
| Reproducible modpack management | packwiz |
| Configuration version control | Git |
| Modpack distribution | `.mrpack` and versioned manifests |
| Full environment preservation | Instance backups |
| Structure migration | WorldEdit |
| Structure visualization | Litematica |
| World conversion | Chunker |
| World trimming | MCA Selector |
| Local gameplay storage | SSD |
| Central archives and backups | NAS |
| Automation | Bash or Python |
| Lifecycle integration | Prism custom commands |
| Vanilla troubleshooting | Official Minecraft Launcher |

## 29. Final Recommendation

### Adopt

**Prism Launcher**

Establish Prism as the standard Minecraft Java Edition launcher across Linux, Windows, and macOS computers.

**Modrinth**

Use Modrinth as the preferred source for mods and modpacks.

**CurseForge**

Use CurseForge as the primary complementary distribution source.

**Fabric**

Use Fabric as the default mod loader for lightweight, performance-oriented, and creative-building clients.

**packwiz**

Use packwiz when maintaining shared or reproducible Minecraft modpacks across multiple computers.

**Fabulously Optimized**

Use as an initial performance-oriented baseline where its included functionality meets the requirements.

### Evaluate

- NeoForge for modern content-heavy modpacks.
- ATLauncher as the primary alternative launcher.
- X Minecraft Launcher for advanced resource-management capabilities.
- Modrinth App for users preferring a simpler graphical experience.

### Retain as Compatibility Utilities

- Official Minecraft Launcher.
- CurseForge App.
- FTB App.
- Technic Launcher.

### Do Not Standardize On

- Proprietary PvP-focused clients.
- Launchers requiring subscriptions for essential functionality.
- Launchers that bypass legitimate Minecraft licensing.
- Launchers dependent on a single repository when broader compatibility is needed.
- Unmaintained or unofficial launcher distributions.

### Architectural Decision

The preferred Minecraft client-management architecture separates the launcher from the modpack definition, content repositories, server runtime, and persistent world data.

```text
Distribution Sources
Modrinth / CurseForge / GitHub
              |
              v
Modpack Management
packwiz + Git
              |
              v
Versioned Modpack Releases
              |
              v
Client Management
Prism Launcher
              |
              v
Minecraft Runtime
Fabric / NeoForge / Forge
              |
              v
Minecraft Java Edition
```

This separation provides:

- Open-source tooling.
- Repository independence.
- Reproducible installations.
- Controlled upgrades.
- Independent client instances.
- Cross-platform compatibility.
- Reduced configuration drift.
- Simplified household administration.
- No required launcher subscriptions.
- Long-term portability.

**Prism Launcher is the preferred client launcher, while packwiz and Git provide the preferred foundation for centrally managed, reproducible modpacks.**

## 30. References

### Prism Launcher

- https://prismlauncher.org/
- https://github.com/PrismLauncher/PrismLauncher
- https://prismlauncher.org/wiki/getting-started/create-instance/
- https://prismlauncher.org/wiki/getting-started/download-mods/
- https://prismlauncher.org/wiki/getting-started/command-line-interface/
- https://prismlauncher.org/wiki/getting-started/data-location/
- https://prismlauncher.org/wiki/help-pages/custom-commands/
- https://prismlauncher.org/wiki/help-pages/java-settings/

### Alternative Launchers

- https://atlauncher.com/
- https://github.com/ATLauncher/ATLauncher
- https://modrinth.com/app
- https://github.com/modrinth/code
- https://multimc.org/
- https://github.com/MultiMC/Launcher
- https://gdlauncher.com/
- https://github.com/gorilla-devs/GDLauncher-Carbon
- https://www.curseforge.com/download/app
- https://www.feed-the-beast.com/ftb-app
- https://www.technicpack.net/download
- https://github.com/HMCL-dev/HMCL
- https://github.com/Voxelum/x-minecraft-launcher

### Mod Loaders

- https://fabricmc.net/
- https://neoforged.net/
- https://minecraftforge.net/
- https://quiltmc.org/

### Modpack Management

- https://packwiz.infra.link/
- https://github.com/packwiz/packwiz
- https://docs.modrinth.com/docs/modpacks/format_definition/

### Performance Modpacks

- https://modrinth.com/modpack/fabulously-optimized
- https://modrinth.com/modpack/simply-optimized
- https://modrinth.com/modpack/adrenaline
- https://modrinth.com/modpack/additive

## 31. Evaluation Limitations

This evaluation is based on upstream repositories, published documentation, licensing information, and documented capabilities rather than independent performance benchmarks.

Prism Launcher was selected as the preferred standard based on its architecture, licensing, ecosystem independence, and operational suitability, consistent with the stated technology preference.

The following require validation before production adoption:

- Exact launcher and Minecraft version compatibility.
- Historical mod loader compatibility.
- Platform-specific installation behavior.
- Modpack import and export completeness.
- Java runtime requirements for newer Minecraft versions.
- Mod redistribution restrictions.
- Client/server compatibility.
- Command-line behavior across launcher releases.
- Performance and memory requirements.
- Automated modpack synchronization behavior.

The recommended household management architecture, repository structure, release process, and configuration ownership model are proposed implementation designs rather than functionality provided automatically by Prism Launcher.

No launchers or modpacks were installed or benchmarked as part of this evaluation.