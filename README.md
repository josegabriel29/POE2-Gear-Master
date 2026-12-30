# POE2 Market Gear Master — Windows desktop

Windows desktop utility for Path of Exile 2.

## Current features
- PoE2 market overview estimates for supported unique-item categories through poe.ninja's economy API.
- League selection, item filtering, and market detail view.
- Gear slots with clipboard paste, local save, and JSON import.
- Path of Building PoE2 export-code decoder: imports a build code, previews character level/class/ascendancy, skills/gems, items, and passive-tree spec counts.
- Optional Path of Building headless comparison bridge: imports the PoB XML build, swaps a candidate item into a selected equipment slot, and reads DPS/defence outputs from PoB's own calculation engine.
- GGG Account Import tab documents the official OAuth registration blocker.

## Run
1. Install Python 3.11+ on Windows.
2. Double-click `run_windows.bat`.

## Build an EXE
Run `build_windows.bat`. The executable is written to `dist\\POE2MarketGearMaster.exe`.

## Configure real PoB calculations
The PoB build-code preview works without the engine setup. For calculated before/after DPS:
1. Install or clone the official Path of Building Community PoE2 source repository: https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2
2. Install LuaJIT for Windows.
3. In the app's **PoB Damage Engine** tab, select the repository folder (the one containing `src`) and `luajit.exe`.
4. Paste a Path of Building export code.
5. Paste a candidate item's full in-game Ctrl+C text, select the equipment slot, and run the comparison.

The bridge uses PoB's own `HeadlessWrapper.lua`, item parser, and calculation output. The PoB source folder and LuaJIT are external prerequisites; they are not bundled into this application. If the PoB project changes its internal headless interface, the bridge may need maintenance. The app does not access game memory or modify game files.

## Current limitations
- PoB build-code import and preview is independent of the engine configuration.
- Headless calculations require a compatible local PoB PoE2 source checkout and LuaJIT. This environment cannot run the Windows/LuaJIT engine, so the end-to-end calculation has not yet been verified here.
- Candidate comparison currently replaces one selected slot in the imported build. It reports Combined DPS, Full DPS, Life, Energy Shield, Armour, and Evasion; it does not yet search the market automatically for the best item.
- Market data is an estimate and does not guarantee a live listing.
- Automatic GGG character import is not active. GGG's developer documentation currently says new application registrations cannot be processed. A public OAuth client registered specifically for this app is required before sign-in can be enabled. The app does not borrow another tool's OAuth client, request passwords or session cookies, scrape undocumented profile endpoints, read game memory, or modify game files. PoE2 stash access is not assumed.

## Links
- GGG developer documentation: https://www.pathofexile.com/developer/docs
- Path of Building Community PoE2: https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2
- poe.ninja API documentation: https://poe.ninja/docs/api
- Official PoE2 trade: https://www.pathofexile2.com/trade

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. Path of Building is a separate community project.
