# POE2 Gear Master — Windows v1

Windows desktop prototype configured for **maximum damage** and **unlimited budget**.

## Run from source
1. Install Python 3.11+ for Windows: https://www.python.org/downloads/windows/ (enable Add Python to PATH).
2. Extract this folder.
3. Double-click `run_windows.bat`.

## Features
- Character metadata fields: account, character, class, level, league.
- Import a JSON file with character metadata and `items` or `equipment` list.
- Add item text copied in-game using Ctrl+C; choose an equipment slot.
- Transparent heuristic modifier scoring and gear comparison.
- Local autosave in `Documents/POE2_Gear_Master/character.json`.
- Export a text report and open the official PoE2 trade site.

## Automatic import status
The documented GGG character API requires OAuth. GGG's developer documentation currently says it cannot process new application registrations. This app does not scrape undocumented profile endpoints, read game files, or ask for your game password. Until GGG permits a registered OAuth client, v1 supports JSON import and copied item text. An approved OAuth connector can be added later.

## Optimization limitations
The score is a v1 heuristic, not a real DPS simulator or best-in-slot engine. It does not yet model active skill, support gems, passive tree, ailment mechanics, enemy defenses, breakpoints, defensive tradeoffs, or live item prices. Unlimited budget means no price cap is applied; market availability is not verified.

Official API documentation: https://www.pathofexile.com/developer/docs

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
