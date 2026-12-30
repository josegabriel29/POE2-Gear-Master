# POE2 Market Gear Master — Windows desktop

Windows desktop utility for Path of Exile 2. Current prototype includes:
- PoE2 market overview estimates for supported unique-item categories through poe.ninja's documented economy API.
- League selection, item filtering, and market detail view.
- Gear slots with clipboard paste, local save, and JSON import.
- A transparent first-pass stat heuristic to compare a candidate with equipped gear.
- A GGG Account Import tab that explains the official OAuth registration blocker.

## Run
1. Install Python 3.11+ on Windows.
2. Double-click `run_windows.bat`.
3. The launcher installs dependencies and starts the app.

## Build an EXE
Run `build_windows.bat`. The executable is written to `dist\\POE2MarketGearMaster.exe`.

## Current limitations
The score is not a Path of Building DPS simulation. It does not yet model skill gems, support gems, passive tree, enemy defenses, ailment mechanics, breakpoints, or full defensive tradeoffs. Market data is an estimate and does not guarantee a live listing.

Automatic character import is not active. GGG's developer documentation currently says new application registrations cannot be processed. A public OAuth client registered specifically for this app is required before sign-in can be enabled. The app does not borrow another tool's OAuth client, request passwords or session cookies, scrape undocumented profile endpoints, read game memory, or modify game files. PoE2 stash access is not assumed.

## Links
- GGG developer documentation: https://www.pathofexile.com/developer/docs
- poe.ninja API documentation: https://poe.ninja/docs/api
- Official PoE2 trade: https://www.pathofexile2.com/trade

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
