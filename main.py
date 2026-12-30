import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json, re, threading, webbrowser, base64, zlib, xml.etree.ElementTree as ET, subprocess, tempfile, os
from pathlib import Path
import requests

APP_DIR = Path.home() / "AppData" / "Local" / "POE2MarketGearMaster"
APP_DIR.mkdir(parents=True, exist_ok=True)
SAVE_FILE = APP_DIR / "gear.json"
API = "https://poe.ninja/poe2/api"
TRADE_URL = "https://www.pathofexile2.com/trade"
HEADERS = {"User-Agent": "POE2-Market-Gear-Master/0.1 (Windows desktop utility)"}
CATEGORIES = {
    "Unique Weapons": "UniqueWeapons", "Unique Armour": "UniqueArmours",
    "Unique Accessories": "UniqueAccessories", "Unique Flasks": "UniqueFlasks",
    "Unique Charms": "UniqueCharms", "Unique Jewels": "UniqueJewels",
    "Unique Relics": "UniqueSanctumRelics", "Unique Tablets": "UniqueTablets",
    "Precursor Tablets": "PrecursorTablets",
}
SLOTS = ["Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2",
         "Belt", "Weapon", "Off-hand", "Flask 1", "Flask 2", "Charm"]

def request_json(url, params=None):
    r = requests.get(url, params=params, headers=HEADERS, timeout=18)
    r.raise_for_status()
    return r.json()

def parse_item_text(raw):
    lines = [x.strip() for x in raw.splitlines() if x.strip()]
    name = lines[0] if lines else "Unnamed item"
    stats = {}
    patterns = [
        (r"\+(\d+)\s+to maximum Life", "life"),
        (r"\+(\d+)\s+to maximum Mana", "mana"),
        (r"\+(\d+)%\s+to Fire Resistance", "fire_res"),
        (r"\+(\d+)%\s+to Cold Resistance", "cold_res"),
        (r"\+(\d+)%\s+to Lightning Resistance", "light_res"),
        (r"\+(\d+)%\s+to Chaos Resistance", "chaos_res"),
        (r"\+(\d+)%\s+to all Elemental Resistances", "all_res"),
        (r"\+(\d+)%\s+to (?:Global )?Critical Strike Chance", "crit"),
        (r"\+(\d+)%\s+to (?:Attack|Cast) Speed", "speed"),
        (r"\+(\d+)%\s+increased (?:Spell|Physical|Elemental|Fire|Cold|Lightning) Damage", "damage"),
        (r"\+(\d+)\s+to Strength", "strength"),
        (r"\+(\d+)\s+to Dexterity", "dexterity"),
        (r"\+(\d+)\s+to Intelligence", "intelligence"),
        (r"Armour:\s*(\d+)", "armour"),
        (r"Evasion Rating:\s*(\d+)", "evasion"),
        (r"Energy Shield:\s*(\d+)", "es"),
    ]
    for pat, key in patterns:
        m = re.search(pat, raw, re.I)
        if m:
            try: stats[key] = float(m.group(1))
            except ValueError: pass
    return {"name": name, "text": raw, "stats": stats}

def score(stats):
    weights = {"life": 1.2, "all_res": 1.0, "fire_res": .45, "cold_res": .45,
               "light_res": .45, "chaos_res": .35, "crit": 1.3, "speed": 1.5,
               "damage": 1.0, "strength": .12, "dexterity": .12, "intelligence": .12,
               "armour": .012, "evasion": .012, "es": .035, "mana": .15}
    return sum(v * weights.get(k, 0) for k, v in stats.items() if isinstance(v, (int, float)))

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("POE2 Market Gear Master")
        self.geometry("1120x760")
        self.minsize(900, 620)
        self.configure(bg="#11151d")
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure(".", background="#1b2330", foreground="#e8edf5", fieldbackground="#0f1722")
        self.style.configure("TNotebook", background="#11151d")
        self.style.configure("TNotebook.Tab", padding=(14, 8), background="#263244", foreground="#e8edf5")
        self.style.configure("Treeview", background="#121b28", fieldbackground="#121b28", foreground="#e8edf5", rowheight=26)
        self.style.configure("Treeview.Heading", background="#29384c", foreground="#ffffff")
        self.style.configure("TButton", padding=7)
        self.gear = self.load_gear()
        self.leagues = ["Standard"]
        self.build_ui()
        self.refresh_leagues()

    def load_gear(self):
        if SAVE_FILE.exists():
            try: return json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            except Exception: pass
        return {"character": "My Character", "league": "Standard", "gear": {}}

    def save_gear(self):
        SAVE_FILE.write_text(json.dumps(self.gear, indent=2), encoding="utf-8")
        self.status.set("Gear saved locally.")

    def build_ui(self):
        header = tk.Frame(self, bg="#11151d")
        header.pack(fill="x", padx=18, pady=(14, 8))
        tk.Label(header, text="POE2 MARKET GEAR MASTER", bg="#11151d", fg="#f3b64b",
                 font=("Segoe UI", 19, "bold")).pack(side="left")
        self.status = tk.StringVar(value="Ready")
        tk.Label(header, textvariable=self.status, bg="#11151d", fg="#9eafc5").pack(side="right")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=10)
        self.market_tab = tk.Frame(self.tabs, bg="#17202c")
        self.gear_tab = tk.Frame(self.tabs, bg="#17202c")
        self.compare_tab = tk.Frame(self.tabs, bg="#17202c")
        self.account_tab = tk.Frame(self.tabs, bg="#17202c")
        self.pob_tab = tk.Frame(self.tabs, bg="#17202c")
        self.tabs.add(self.pob_tab, text="PoB Damage Engine")
        self.tabs.add(self.account_tab, text="GGG Account Import")
        self.tabs.add(self.market_tab, text="Market Price")
        self.tabs.add(self.gear_tab, text="My Gear")
        self.tabs.add(self.compare_tab, text="Upgrade Compare")
        self.build_account()
        self.build_pob()
        self.build_market()
        self.build_gear()
        self.build_compare()

    def build_account(self):
        wrap = tk.Frame(self.account_tab, bg="#17202c")
        wrap.pack(fill="both", expand=True, padx=24, pady=22)
        tk.Label(wrap, text="OFFICIAL GGG CHARACTER IMPORT", bg="#17202c", fg="#f3b64b",
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 12))
        tk.Label(wrap, text="Primary import method: sign in through Grinding Gear Games OAuth and read only the characters and equipment that you authorize.",
                 bg="#17202c", fg="#e8edf5", wraplength=850, justify="left").pack(anchor="w")
        tk.Label(wrap, text="Connection status", bg="#17202c", fg="white").pack(anchor="w", pady=(24, 4))
        self.ggg_status = tk.StringVar(value="Waiting for an approved GGG OAuth application.")
        tk.Label(wrap, textvariable=self.ggg_status, bg="#17202c", fg="#f3b64b",
                 wraplength=850, justify="left").pack(anchor="w")
        ttk.Button(wrap, text="Check GGG OAuth setup", command=self.check_ggg_setup).pack(anchor="w", pady=14)
        ttk.Button(wrap, text="Import gear from item clipboard (temporary)", command=self.use_clipboard_import).pack(anchor="w")
        tk.Label(wrap, text="GGG currently says it cannot process new application registrations. A public OAuth client issued for this specific app is required before sign-in can be enabled. We will not borrow another tool's client ID or ask for your password / session cookie.",
                 bg="#17202c", fg="#aebbd0", wraplength=850, justify="left").pack(anchor="w", pady=(22, 8))
        tk.Label(wrap, text="Requested access (subject to GGG approval): account:profile and account:characters. PoE2 stash access is not assumed. No game-memory reading, game-file modification, botting, or automated gameplay.",
                 bg="#17202c", fg="#aebbd0", wraplength=850, justify="left").pack(anchor="w")
        tk.Label(wrap, text="This product isn't affiliated with or endorsed by Grinding Gear Games in any way.",
                 bg="#17202c", fg="#8f9db1", wraplength=850, justify="left").pack(anchor="w", pady=(20, 0))

    def check_ggg_setup(self):
        self.ggg_status.set("OAuth import is blocked until GGG accepts registrations or explicitly authorizes a public client for this project.")

    def use_clipboard_import(self):
        self.tabs.select(self.gear_tab)
        self.paste_clipboard()
        self.status.set("Clipboard item ready. Choose a slot and save it.")

    def build_pob(self):
        f = self.pob_tab
        top = tk.Frame(f, bg="#17202c"); top.pack(fill="x", padx=14, pady=12)
        tk.Label(top, text="Path of Building PoE2 source folder", bg="#17202c", fg="white").grid(row=0, column=0, sticky="w")
        self.pob_source_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.pob_source_var, width=74).grid(row=1, column=0, padx=(0,8), sticky="ew")
        ttk.Button(top, text="Browse", command=self.choose_pob_source).grid(row=1, column=1)
        tk.Label(top, text="LuaJIT executable (luajit.exe)", bg="#17202c", fg="white").grid(row=2, column=0, sticky="w", pady=(8,0))
        self.luajit_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.luajit_var, width=74).grid(row=3, column=0, padx=(0,8), sticky="ew")
        ttk.Button(top, text="Browse", command=self.choose_luajit).grid(row=3, column=1)
        top.columnconfigure(0, weight=1)
        codebox = tk.LabelFrame(f, text="Paste Path of Building export code", bg="#17202c", fg="#f3b64b")
        codebox.pack(fill="x", padx=14, pady=6)
        self.pob_code_text = tk.Text(codebox, height=4, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.pob_code_text.pack(fill="x", padx=8, pady=8)
        buttons = tk.Frame(f, bg="#17202c"); buttons.pack(fill="x", padx=14, pady=4)
        ttk.Button(buttons, text="Decode / Preview Build", command=self.preview_pob_build).pack(side="left")
        ttk.Button(buttons, text="Save Build XML", command=self.save_pob_xml).pack(side="left", padx=8)
        candidate = tk.LabelFrame(f, text="Candidate item test (PoB calculation)", bg="#17202c", fg="#f3b64b")
        candidate.pack(fill="x", padx=14, pady=8)
        row = tk.Frame(candidate, bg="#17202c"); row.pack(fill="x", padx=8, pady=6)
        tk.Label(row, text="Replace slot:", bg="#17202c", fg="white").pack(side="left")
        self.pob_slot_var = tk.StringVar(value="Weapon 1")
        ttk.Combobox(row, textvariable=self.pob_slot_var,
                     values=["Weapon 1","Weapon 2","Helmet","Body Armour","Gloves","Boots","Amulet","Ring 1","Ring 2","Ring 3","Belt","Charm 1","Charm 2","Charm 3","Flask 1","Flask 2"],
                     width=18, state="readonly").pack(side="left", padx=8)
        ttk.Button(row, text="Run PoB DPS comparison", command=self.run_pob_comparison).pack(side="left", padx=8)
        self.pob_candidate_text = tk.Text(candidate, height=5, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.pob_candidate_text.pack(fill="x", padx=8, pady=(0,8))
        self.pob_result = tk.Text(f, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.pob_result.pack(fill="both", expand=True, padx=14, pady=(0,14))
        self.pob_result.insert("1.0", "Paste a PoB export code to preview the build. For true DPS comparison, configure the PoE2 PoB source folder and a LuaJIT executable. The runner uses PoB's own calculation output; it does not inject into or interact with the game.")

    def choose_pob_source(self):
        path = filedialog.askdirectory(title="Select Path of Building PoE2 source folder (contains src)")
        if path:
            self.pob_source_var.set(path)

    def choose_luajit(self):
        path = filedialog.askopenfilename(title="Select LuaJIT executable", filetypes=[("Executable","*.exe"),("All files","*.*")])
        if path:
            self.luajit_var.set(path)

    def decode_pob_xml(self):
        code = self.pob_code_text.get("1.0", "end").strip()
        if not code:
            raise ValueError("Paste a Path of Building export code first.")
        code = re.sub(r"\s+", "", code)
        code += "=" * ((4 - len(code) % 4) % 4)
        try:
            compressed = base64.urlsafe_b64decode(code.encode("ascii"))
        except Exception as e:
            raise ValueError("That does not look like a valid URL-safe PoB export code.") from e
        xml_bytes = None
        for window in (zlib.MAX_WBITS, -zlib.MAX_WBITS, zlib.MAX_WBITS | 32):
            try:
                xml_bytes = zlib.decompress(compressed, window)
                break
            except zlib.error:
                continue
        if xml_bytes is None:
            raise ValueError("Could not decompress this PoB code. Make sure you pasted the full export code.")
        try:
            root = ET.fromstring(xml_bytes)
        except ET.ParseError as e:
            raise ValueError("The decoded PoB data was not valid XML.") from e
        if root.tag != "PathOfBuilding":
            raise ValueError("This does not appear to be a Path of Building build.")
        return root, xml_bytes

    def pob_summary(self, root):
        build = root.find("Build")
        attrs = build.attrib if build is not None else {}
        lines = ["PATH OF BUILDING BUILD IMPORT", "=" * 38,
                 "Name: " + attrs.get("name", "Unnamed build"),
                 "Class: " + attrs.get("className", "Unknown"),
                 "Ascendancy: " + attrs.get("ascendClassName", "Not set"),
                 "Level: " + attrs.get("level", "Unknown"),
                 "Main skill group: " + attrs.get("mainSocketGroup", "Not specified")]
        skills = root.find("Skills")
        gems = []
        if skills is not None:
            for gem in skills.findall(".//Gem"):
                name = gem.get("name") or gem.get("skillId") or "Unknown gem"
                if name not in gems: gems.append(name)
        lines += ["", "Gems detected: " + str(len(gems))]
        lines += ["  • " + x for x in gems[:24]]
        items = root.find("Items")
        item_nodes = items.findall(".//Item") if items is not None else []
        lines += ["", "Item entries: " + str(len(item_nodes))]
        for node in item_nodes[:30]:
            raw = node.text or ""
            first = next((x.strip() for x in raw.splitlines() if x.strip()), "Unnamed item")
            lines.append("  • " + first)
        specs = root.findall(".//Spec")
        lines += ["", "Passive tree specs: " + str(len(specs))]
        for index, spec in enumerate(specs, 1):
            nodes = spec.get("nodes", "").split(",")
            lines.append(f"  • Spec {index}: {len([n for n in nodes if n.strip()])} allocated node IDs")
        lines += ["", "The build code includes build configuration and item/skill data. PoB itself remains the source of truth for calculated DPS."]
        return "\n".join(lines)

    def preview_pob_build(self):
        try:
            root, _ = self.decode_pob_xml()
            self.pob_result.delete("1.0", "end")
            self.pob_result.insert("1.0", self.pob_summary(root))
            self.status.set("PoB build decoded successfully.")
        except Exception as e:
            messagebox.showerror("PoB import", str(e))

    def save_pob_xml(self):
        try:
            _, data = self.decode_pob_xml()
            path = filedialog.asksaveasfilename(defaultextension=".xml", filetypes=[("PoB XML","*.xml")], initialfile="POE2-build.xml")
            if path:
                Path(path).write_bytes(data)
                self.status.set("Decoded PoB XML saved.")
        except Exception as e:
            messagebox.showerror("PoB import", str(e))

    def run_pob_comparison(self):
        try:
            root, xml_bytes = self.decode_pob_xml()
            source = Path(self.pob_source_var.get()).expanduser()
            lua = Path(self.luajit_var.get()).expanduser()
            runner = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "pob_engine_runner.lua"
            src_dir = source / "src"
            if not (src_dir / "HeadlessWrapper.lua").is_file():
                raise ValueError("Select the Path of Building PoE2 repository/source folder whose src directory contains HeadlessWrapper.lua.")
            if not lua.is_file():
                raise ValueError("Select a valid LuaJIT executable (luajit.exe).")
            if not runner.is_file():
                raise ValueError("pob_engine_runner.lua is missing. Download the complete project folder again.")
            candidate = self.pob_candidate_text.get("1.0", "end").strip()
            if not candidate:
                raise ValueError("Paste the candidate item's complete in-game Ctrl+C text.")
            slot = self.pob_slot_var.get()
            work = APP_DIR / "pob_engine"
            work.mkdir(parents=True, exist_ok=True)
            xml_path, item_path, output_path = work / "build.xml", work / "candidate.txt", work / "result.json"
            xml_path.write_bytes(xml_bytes)
            item_path.write_text(candidate, encoding="utf-8")
            if output_path.exists(): output_path.unlink()
            self.status.set("Running Path of Building calculation…")
            def worker():
                try:
                    result = subprocess.run([str(lua), str(runner), str(xml_path), str(item_path), slot, str(output_path)],
                        cwd=str(src_dir), capture_output=True, text=True, timeout=120)
                    if result.returncode != 0:
                        raise RuntimeError((result.stderr or result.stdout or "PoB headless process failed")[-3500:])
                    if not output_path.is_file():
                        raise RuntimeError("PoB runner finished without writing a result file. " + (result.stdout or "")[-1000:])
                    payload = json.loads(output_path.read_text(encoding="utf-8"))
                    self.after(0, lambda: self.show_pob_result(payload))
                except Exception as e:
                    self.after(0, lambda: self.pob_failed(str(e)))
            threading.Thread(target=worker, daemon=True).start()
        except Exception as e:
            messagebox.showerror("PoB engine setup", str(e))

    def show_pob_result(self, data):
        before, after = data.get("before", {}), data.get("after", {})
        lines = ["PATH OF BUILDING ENGINE RESULT", "=" * 38,
                 "Candidate slot: " + data.get("slot", "Unknown"),
                 "Candidate item: " + data.get("candidate", "Unknown"), "",
                 f"Combined DPS: {before.get('CombinedDPS', 0):,.2f} → {after.get('CombinedDPS', 0):,.2f}",
                 f"DPS change: {data.get('dps_delta', 0):+,.2f} ({data.get('dps_percent', 0):+.2f}%)",
                 f"Full DPS: {before.get('FullDPS', 0):,.2f} → {after.get('FullDPS', 0):,.2f}",
                 f"Life: {before.get('Life', 0):,.0f} → {after.get('Life', 0):,.0f}",
                 f"Energy Shield: {before.get('EnergyShield', 0):,.0f} → {after.get('EnergyShield', 0):,.0f}",
                 f"Armour: {before.get('Armour', 0):,.0f} → {after.get('Armour', 0):,.0f}",
                 f"Evasion: {before.get('Evasion', 0):,.0f} → {after.get('Evasion', 0):,.0f}",
                 "", "These values come from the Path of Building PoE2 calculation engine for the imported build and candidate item."]
        self.pob_result.delete("1.0", "end"); self.pob_result.insert("1.0", "\\n".join(lines))
        self.status.set("Path of Building calculation completed.")

    def pob_failed(self, error):
        self.status.set("PoB engine calculation failed.")
        messagebox.showerror("PoB engine error", error)

    def build_market(self):
        f = self.market_tab
        bar = tk.Frame(f, bg="#17202c"); bar.pack(fill="x", padx=14, pady=14)
        tk.Label(bar, text="League", bg="#17202c", fg="white").pack(side="left")
        self.league_var = tk.StringVar(value="Standard")
        self.league_box = ttk.Combobox(bar, textvariable=self.league_var, values=self.leagues, width=22, state="readonly")
        self.league_box.pack(side="left", padx=8)
        tk.Label(bar, text="Category", bg="#17202c", fg="white").pack(side="left", padx=(12, 0))
        self.category_var = tk.StringVar(value="Unique Armour")
        ttk.Combobox(bar, textvariable=self.category_var, values=list(CATEGORIES), width=22, state="readonly").pack(side="left", padx=8)
        tk.Label(bar, text="Filter name", bg="#17202c", fg="white").pack(side="left", padx=(12, 0))
        self.market_filter = tk.StringVar()
        ttk.Entry(bar, textvariable=self.market_filter, width=24).pack(side="left", padx=8)
        ttk.Button(bar, text="Load Market", command=self.load_market).pack(side="left", padx=8)
        ttk.Button(bar, text="Open Official Trade", command=lambda: webbrowser.open(TRADE_URL)).pack(side="left", padx=4)
        cols = ("name", "base", "price", "listings", "level")
        self.market_tree = ttk.Treeview(f, columns=cols, show="headings")
        for c, title, width in [("name","Item",260),("base","Base Type",250),("price","Estimated Price",150),("listings","Listings",110),("level","Level Req.",100)]:
            self.market_tree.heading(c, text=title); self.market_tree.column(c, width=width, anchor="w")
        self.market_tree.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self.market_tree.bind("<<TreeviewSelect>>", self.market_selected)
        self.market_detail = tk.Text(f, height=7, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.market_detail.pack(fill="x", padx=14, pady=(0, 14))
        self.market_detail.insert("1.0", "Select an item to see its modifiers and price context.")
        self.market_data = []

    def build_gear(self):
        f = self.gear_tab
        top = tk.Frame(f, bg="#17202c"); top.pack(fill="x", padx=14, pady=14)
        tk.Label(top, text="Character", bg="#17202c", fg="white").pack(side="left")
        self.char_var = tk.StringVar(value=self.gear.get("character", "My Character"))
        ttk.Entry(top, textvariable=self.char_var, width=25).pack(side="left", padx=8)
        ttk.Button(top, text="Import Gear JSON", command=self.import_json).pack(side="left", padx=6)
        ttk.Button(top, text="Save Gear", command=self.save_from_ui).pack(side="left", padx=6)
        body = tk.Frame(f, bg="#17202c"); body.pack(fill="both", expand=True, padx=14, pady=(0,14))
        left = tk.Frame(body, bg="#17202c"); left.pack(side="left", fill="y")
        tk.Label(left, text="Equipment slot", bg="#17202c", fg="white").pack(anchor="w")
        self.slot_var = tk.StringVar(value=SLOTS[0])
        self.slot_box = ttk.Combobox(left, textvariable=self.slot_var, values=SLOTS, state="readonly", width=20)
        self.slot_box.pack(anchor="w", pady=6)
        self.slot_box.bind("<<ComboboxSelected>>", self.slot_selected)
        ttk.Button(left, text="Paste from Clipboard", command=self.paste_clipboard).pack(fill="x", pady=4)
        ttk.Button(left, text="Save Slot", command=self.save_slot).pack(fill="x", pady=4)
        ttk.Button(left, text="Clear Slot", command=self.clear_slot).pack(fill="x", pady=4)
        tk.Label(body, text="Copied item text / current slot item", bg="#17202c", fg="white").pack(anchor="w")
        self.gear_text = tk.Text(body, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.gear_text.pack(fill="both", expand=True, padx=(10,0))
        self.slot_selected()

    def build_compare(self):
        f = self.compare_tab
        top = tk.Frame(f, bg="#17202c"); top.pack(fill="x", padx=14, pady=14)
        tk.Label(top, text="Compare candidate against equipped slot", bg="#17202c", fg="white").pack(side="left")
        self.compare_slot = tk.StringVar(value=SLOTS[0])
        ttk.Combobox(top, textvariable=self.compare_slot, values=SLOTS, state="readonly", width=18).pack(side="left", padx=8)
        ttk.Button(top, text="Compare pasted candidate", command=self.compare_candidate).pack(side="left", padx=8)
        self.compare_text = tk.Text(f, bg="#0d1520", fg="#d9e3f0", insertbackground="white", wrap="word")
        self.compare_text.pack(fill="both", expand=True, padx=14, pady=(0,14))
        self.compare_text.insert("1.0", "Paste a candidate item in My Gear, then compare it here. Scores are a first-pass heuristic, not a full character DPS simulation.")

    def refresh_leagues(self):
        def work():
            try:
                data = request_json(API + "/economy/leagues")
                vals = [x.get("id") or x.get("name") for x in data if x.get("id") or x.get("name")]
                self.after(0, lambda: self.set_leagues(vals))
            except Exception:
                self.after(0, lambda: self.status.set("League list unavailable; using Standard."))
        threading.Thread(target=work, daemon=True).start()

    def set_leagues(self, vals):
        if vals:
            self.leagues = vals
            self.league_box["values"] = vals
            preferred = self.gear.get("league", vals[0])
            self.league_var.set(preferred if preferred in vals else vals[0])
            self.status.set("League list updated.")

    def load_market(self):
        cat, league = CATEGORIES[self.category_var.get()], self.league_var.get()
        self.status.set("Loading market data…")
        def work():
            try:
                data = request_json(API + "/economy/stash/current/item/overview", {"league": league, "type": cat})
                self.after(0, lambda: self.show_market(data.get("lines", [])))
            except Exception as e:
                self.after(0, lambda: self.status.set("Market request failed: " + str(e)[:130]))
        threading.Thread(target=work, daemon=True).start()

    def show_market(self, lines):
        self.market_data = lines
        self.market_tree.delete(*self.market_tree.get_children())
        q = self.market_filter.get().lower()
        for i, x in enumerate(lines):
            name, base = x.get("name", ""), x.get("baseType", "")
            if q and q not in (name + " " + base).lower(): continue
            price = x.get("primaryValue", x.get("chaosValue", "—"))
            self.market_tree.insert("", "end", iid=str(i), values=(name, base, f"{price} (league ref.)",
                x.get("listingCount", "—"), x.get("levelRequired", "—")))
        self.status.set(f"Loaded {len(lines)} market entries. Prices are estimates; data refreshes periodically.")

    def market_selected(self, _=None):
        sel = self.market_tree.selection()
        if not sel: return
        x = self.market_data[int(sel[0])]
        bits = [x.get("name", ""), x.get("baseType", ""),
                f"Estimated league value: {x.get('primaryValue', x.get('chaosValue','—'))}",
                f"Current listings counted: {x.get('listingCount','—')}", "Modifiers:"]
        for mod in x.get("explicitModifiers", []) + x.get("implicitModifiers", []):
            bits.append(str(mod.get("text", mod)))
        self.market_detail.delete("1.0", "end")
        self.market_detail.insert("1.0", "\n".join(bits))

    def slot_selected(self, _=None):
        slot = self.slot_var.get()
        self.gear_text.delete("1.0", "end")
        self.gear_text.insert("1.0", self.gear.get("gear", {}).get(slot, ""))

    def paste_clipboard(self):
        try:
            txt = self.clipboard_get()
            self.gear_text.delete("1.0", "end"); self.gear_text.insert("1.0", txt)
            self.status.set("Clipboard item pasted.")
        except Exception:
            messagebox.showwarning("Clipboard", "Clipboard is empty or does not contain text.")

    def save_slot(self):
        self.gear.setdefault("gear", {})[self.slot_var.get()] = self.gear_text.get("1.0", "end").strip()
        self.save_gear()

    def clear_slot(self):
        self.gear.setdefault("gear", {}).pop(self.slot_var.get(), None)
        self.gear_text.delete("1.0", "end")
        self.save_gear()

    def save_from_ui(self):
        self.gear["character"] = self.char_var.get()
        self.gear["league"] = self.league_var.get()
        self.save_slot()

    def import_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not path: return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.gear = {"character": data.get("character", "Imported Character"),
                         "league": data.get("league", self.league_var.get()), "gear": data.get("gear", {})}
            self.char_var.set(self.gear["character"])
            self.slot_selected()
            self.save_gear()
            messagebox.showinfo("Import complete", f"Imported {len(self.gear['gear'])} gear slots.")
        except Exception as e:
            messagebox.showerror("Import failed", str(e))

    def compare_candidate(self):
        slot = self.compare_slot.get()
        equipped_text = self.gear.get("gear", {}).get(slot, "")
        candidate_text = self.gear_text.get("1.0", "end").strip()
        if not candidate_text:
            messagebox.showwarning("Candidate missing", "Paste a candidate item in My Gear first.")
            self.tabs.select(self.gear_tab); return
        equipped, candidate = parse_item_text(equipped_text), parse_item_text(candidate_text)
        old, new = score(equipped["stats"]), score(candidate["stats"])
        delta = new - old
        verdict = "Candidate scores higher" if delta > 0 else "Equipped item scores higher" if delta < 0 else "Scores are tied"
        report = [f"SLOT: {slot}", f"Equipped: {equipped['name']}", f"Candidate: {candidate['name']}", "",
                  f"Equipped heuristic score: {old:.1f}", f"Candidate heuristic score: {new:.1f}",
                  f"Score difference: {delta:+.1f}", verdict, "",
                  "Candidate stats detected: " + (json.dumps(candidate["stats"], indent=2) if candidate["stats"] else "No supported numeric stats detected."),
                  "", "IMPORTANT: This is a rough stat-weight heuristic, not a true DPS simulator. It does not calculate skill interactions, ailment thresholds, breakpoints, or full survivability."]
        self.compare_text.delete("1.0", "end")
        self.compare_text.insert("1.0", "\n".join(report))
        self.tabs.select(self.compare_tab)

if __name__ == "__main__":
    App().mainloop()
