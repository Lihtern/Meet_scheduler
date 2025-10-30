from __future__ import annotations
import json, os, sys, threading
from datetime import datetime, timedelta, date
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import schedule

from storage import (safe_load, safe_save, DATA_DIR, LINKS_FILE, SCHEDULE_FILE, TEMPLATES_FILE, TWO_WEEK_FILE, SETTINGS_FILE)
from constants import DEFAULT_PROFILE_DIR_NAME
from theming import setup_style
from week_cycle import week_color
from meet_join import join_meet_task
from scheduler_runtime import SchedulerThread

class MeetSchedulerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Selenium Scheduler")
        self.geometry("1100x760")
        self.palette = setup_style(self)

        self.links = safe_load(LINKS_FILE, {})
        self.schedule_data = safe_load(SCHEDULE_FILE, [])
        self.templates = safe_load(TEMPLATES_FILE, {})
        self.two_week = safe_load(TWO_WEEK_FILE, {"yellow": [], "blue": []})
        self.settings = safe_load(SETTINGS_FILE, {
            "two_week_enabled": False,
            "current_week": "yellow",
            "auto_week_switch": True,
            "anchor_date": date.today().isoformat(),
            "chrome_user_data_dir": "",
            "chrome_profile_dir": DEFAULT_PROFILE_DIR_NAME,
            "chrome_base_dir": ""
        })

        self.create_widgets()
        self.create_menu()
        self.refresh_all_lists()

        self.scheduler_thread = SchedulerThread(); self.scheduler_thread.start()
        schedule.every().day.at("00:00").do(self.recompute_week_from_anchor)
        self.recompute_week_from_anchor()

    def create_menu(self):
        menubar = tk.Menu(self); self.config(menu=menubar)
        nav = tk.Menu(menubar, tearoff=0)
        nav.add_command(label="Links", command=lambda: self.nb.select(self.tab_links))
        nav.add_command(label="Today", command=lambda: self.nb.select(self.tab_today))
        nav.add_command(label="Templates", command=lambda: self.nb.select(self.tab_templates))
        nav.add_command(label="Two‑Week", command=lambda: self.nb.select(self.tab_two_week))
        nav.add_command(label="Settings", command=lambda: self.nb.select(self.tab_settings))
        menubar.add_cascade(label="Меню", menu=nav)

        actions = tk.Menu(menubar, tearoff=0)
        actions.add_command(label="Start Scheduler", command=self.start_scheduler)
        actions.add_command(label="Stop Scheduler", command=self.stop_scheduler)
        actions.add_separator()
        actions.add_command(label="Clear today's entries", command=self.clear_today_entries)
        actions.add_command(label="Delete ALL schedule entries", command=self.delete_all_schedule_entries)
        actions.add_separator()
        actions.add_command(label="Open data folder", command=self.open_data_folder)
        menubar.add_cascade(label="Действия", menu=actions)

    def open_data_folder(self):
        if sys.platform.startswith('win'):
            os.startfile(DATA_DIR)
        elif sys.platform.startswith('linux'):
            os.system(f"xdg-open '{DATA_DIR}'")
        else:
            os.system(f"open '{DATA_DIR}'")

    def _card(self, parent, title: str):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=(18, 16))
        ttk.Label(frame, text=title, style="CardTitle.TLabel").pack(anchor=tk.W, pady=(0, 10))
        return frame

    def create_widgets(self):
        self.nb = ttk.Notebook(self); self.nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.tab_links = ttk.Frame(self.nb); self.tab_today = ttk.Frame(self.nb); self.tab_templates = ttk.Frame(self.nb); self.tab_two_week = ttk.Frame(self.nb); self.tab_settings = ttk.Frame(self.nb)
        for t in (self.tab_links, self.tab_today, self.tab_templates, self.tab_two_week, self.tab_settings): t.pack_propagate(False)
        self.nb.add(self.tab_links, text="Links"); self.nb.add(self.tab_today, text="Today"); self.nb.add(self.tab_templates, text="Templates"); self.nb.add(self.tab_two_week, text="Two‑Week Mode"); self.nb.add(self.tab_settings, text="Settings")

        left = self._card(self.tab_links, "Links DB (name → Meet URL)")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.links_listbox = tk.Listbox(
            left,
            width=50,
            height=20,
            bg=self.palette["surface"],
            fg=self.palette["text"],
            highlightthickness=1,
            highlightbackground=self.palette["border"],
            highlightcolor=self.palette["border"],
            selectbackground=self.palette["accent"],
            selectforeground=self.palette["accent_text"],
            relief=tk.FLAT,
            activestyle="none",
            exportselection=False,
        )
        self.links_listbox.pack(fill=tk.BOTH, expand=True)
        btn_frame = ttk.Frame(left); btn_frame.pack(pady=8)
        ttk.Button(btn_frame, text="Add", command=self.add_link).grid(row=0, column=0, padx=4)
        ttk.Button(btn_frame, text="Edit", command=self.edit_link).grid(row=0, column=1, padx=4)
        ttk.Button(btn_frame, text="Delete", command=self.delete_link).grid(row=0, column=2, padx=4)
        ttk.Button(btn_frame, text="Import links.json", command=self.import_links).grid(row=0, column=3, padx=4)

        right = self._card(self.tab_links, "Export / Open data folder")
        right.pack(side=tk.LEFT, fill=tk.Y, expand=False, padx=6, pady=6)
        ttk.Button(right, text="Open data folder", command=self.open_data_folder).pack(fill=tk.X)

        mid = self._card(self.tab_today, "Build Today's Schedule"); mid.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        add_frame = ttk.Frame(mid); add_frame.pack(pady=6, anchor=tk.W)
        ttk.Label(add_frame, text="Select name:").grid(row=0, column=0, sticky=tk.W, padx=(0,6))
        self.name_combo = ttk.Combobox(add_frame, values=list(self.links.keys()), width=45); self.name_combo.grid(row=0, column=1, padx=4)
        ttk.Label(add_frame, text="Time (HH:MM):").grid(row=1, column=0, sticky=tk.W, padx=(0,6))
        self.time_entry = ttk.Entry(add_frame, width=10); self.time_entry.grid(row=1, column=1, sticky=tk.W)
        ttk.Label(add_frame, text="Date (YYYY-MM-DD, optional):").grid(row=2, column=0, sticky=tk.W, padx=(0,6))
        self.date_entry = ttk.Entry(add_frame, width=14); self.date_entry.grid(row=2, column=1, sticky=tk.W)
        ttk.Label(add_frame, text="Duration (min):").grid(row=3, column=0, sticky=tk.W, padx=(0,6))
        self.duration_entry = ttk.Entry(add_frame, width=10); self.duration_entry.insert(0, "60"); self.duration_entry.grid(row=3, column=1, sticky=tk.W)
        ttk.Button(add_frame, text="Add to Today", command=self.add_to_today).grid(row=4, column=0, columnspan=2, pady=8)

        ttk.Label(mid, text="Today's Schedule (editable)").pack(anchor=tk.W)
        self.schedule_tree = ttk.Treeview(mid, columns=("date","time","name","url"), show="headings")
        for c in ("date","time","name","url"): self.schedule_tree.heading(c, text=c.capitalize())
        self.schedule_tree.pack(fill=tk.BOTH, expand=True, pady=6)

        sch_btn_frame = ttk.Frame(mid); sch_btn_frame.pack(pady=6)
        ttk.Button(sch_btn_frame, text="Remove Selected", command=self.remove_selected_schedule).grid(row=0, column=0, padx=4)
        ttk.Button(sch_btn_frame, text="Delete ALL entries", command=self.delete_all_schedule_entries).grid(row=0, column=1, padx=4)
        ttk.Button(sch_btn_frame, text="Save Today → Template", command=self.save_today_as_template).grid(row=0, column=2, padx=4)
        ttk.Button(sch_btn_frame, text="Start Scheduler", command=self.start_scheduler).grid(row=0, column=3, padx=4)
        ttk.Button(sch_btn_frame, text="Stop Scheduler", command=self.stop_scheduler).grid(row=0, column=4, padx=4)

        troot = self._card(self.tab_templates, "Templates"); troot.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.templates_listbox = tk.Listbox(
            troot,
            width=50,
            height=10,
            bg=self.palette["surface"],
            fg=self.palette["text"],
            highlightthickness=1,
            highlightbackground=self.palette["border"],
            highlightcolor=self.palette["border"],
            selectbackground=self.palette["accent"],
            selectforeground=self.palette["accent_text"],
            relief=tk.FLAT,
            activestyle="none",
            exportselection=False,
        )
        self.templates_listbox.pack(fill=tk.X)
        tpl_btns = ttk.Frame(troot); tpl_btns.pack(pady=8)
        ttk.Button(tpl_btns, text="Load Template → Today", command=self.load_template_to_today).grid(row=0, column=0, padx=4)
        ttk.Button(tpl_btns, text="Delete Template", command=self.delete_template).grid(row=0, column=1, padx=4)
        ttk.Button(tpl_btns, text="Build Week (choose template)", command=self.build_week_from_template).grid(row=0, column=2, padx=4)
        ttk.Button(tpl_btns, text="Clear All Jobs", command=self.clear_all_jobs).grid(row=0, column=3, padx=4)
        ttk.Button(tpl_btns, text="Save CURRENT week → Template", command=self.save_current_week_as_template).grid(row=0, column=4, padx=4)

        tw = self._card(self.tab_two_week, "Two‑Week Mode (Yellow / Blue)"); tw.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        top = ttk.Frame(tw); top.pack(fill=tk.X, pady=(0,6))
        self.var_two_enabled = tk.BooleanVar(value=self.settings.get("two_week_enabled", False))
        ttk.Checkbutton(top, text="Enable two‑week mode", variable=self.var_two_enabled, command=self.on_two_week_toggle).pack(side=tk.LEFT)
        self.var_auto_switch = tk.BooleanVar(value=self.settings.get("auto_week_switch", True))
        ttk.Checkbutton(top, text="Auto switch from anchor date", variable=self.var_auto_switch, command=self.on_two_week_toggle).pack(side=tk.LEFT, padx=12)
        self.var_current_week = tk.StringVar(value=self.settings.get("current_week", "yellow"))
        radios = ttk.Frame(tw); radios.pack(fill=tk.X, pady=(0,10))
        ttk.Radiobutton(radios, text="Yellow week", variable=self.var_current_week, value="yellow", command=self.on_two_week_toggle).pack(side=tk.LEFT, padx=6)
        ttk.Radiobutton(radios, text="Blue week", variable=self.var_current_week, value="blue", command=self.on_two_week_toggle).pack(side=tk.LEFT, padx=6)
        anc = self._card(tw, "Anchor date for auto switch"); anc.pack(fill=tk.X)
        ttk.Label(anc, text="Anchor date (YYYY-MM-DD):").pack(side=tk.LEFT)
        self.anchor_entry = ttk.Entry(anc, width=14); self.anchor_entry.insert(0, self.settings.get("anchor_date", date.today().isoformat()))
        self.anchor_entry.pack(side=tk.LEFT, padx=8); ttk.Button(anc, text="Set", command=self.set_anchor_date).pack(side=tk.LEFT)
        yellow_card = self._card(tw, "Yellow Week template"); yellow_card.pack(fill=tk.BOTH, expand=True, pady=6)
        ttk.Button(yellow_card, text="Save Today → Yellow Week", command=lambda: self.save_today_to_two_week("yellow")).pack(anchor=tk.W)
        blue_card = self._card(tw, "Blue Week template"); blue_card.pack(fill=tk.BOTH, expand=True, pady=6)
        ttk.Button(blue_card, text="Save Today → Blue Week", command=lambda: self.save_today_to_two_week("blue")).pack(anchor=tk.W)
        act = self._card(tw, "Build from two‑week templates"); act.pack(fill=tk.X, pady=6)
        ttk.Button(act, text="Build selected week → dates", command=self.build_selected_week).pack(side=tk.LEFT, padx=4)
        ttk.Button(act, text="Build two weeks (current then alternate)", command=self.build_two_weeks_cycle).pack(side=tk.LEFT, padx=4)

        sroot = self._card(self.tab_settings, "Chrome profile settings"); sroot.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        ttk.Label(sroot, text="Chrome base directory (contains 'User Data' or your profiles)").pack(anchor=tk.W)
        self.chrome_base_var = tk.StringVar(value=self.settings.get("chrome_base_dir", ""))
        base_row = ttk.Frame(sroot); base_row.pack(fill=tk.X, pady=4)
        self.chrome_base_entry = ttk.Entry(base_row, textvariable=self.chrome_base_var); self.chrome_base_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(base_row, text="Detect", command=self.detect_chrome_base).pack(side=tk.LEFT, padx=4)
        ttk.Button(base_row, text="Browse…", command=self.browse_chrome_base).pack(side=tk.LEFT, padx=4)
        ttk.Label(sroot, text="SeleniumProfile destination (auto)").pack(anchor=tk.W, pady=(8,0))
        self.chrome_udata_var = tk.StringVar(value=self.settings.get("chrome_user_data_dir", ""))
        u_row = ttk.Frame(sroot); u_row.pack(fill=tk.X, pady=4)
        self.chrome_udata_entry = ttk.Entry(u_row, textvariable=self.chrome_udata_var); self.chrome_udata_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(u_row, text="Create/Use SeleniumProfile", command=self.create_selenium_profile).pack(side=tk.LEFT, padx=4)
        prof_row = ttk.Frame(sroot); prof_row.pack(fill=tk.X, pady=4)
        ttk.Label(prof_row, text="Chrome --profile-directory name:").pack(side=tk.LEFT)
        self.profile_dir_var = tk.StringVar(value=self.settings.get("chrome_profile_dir", DEFAULT_PROFILE_DIR_NAME))
        ttk.Entry(prof_row, textvariable=self.profile_dir_var, width=20).pack(side=tk.LEFT, padx=6)
        ttk.Button(prof_row, text="Save Chrome settings", command=self.save_chrome_settings).pack(side=tk.LEFT, padx=4)

    def refresh_all_lists(self):
        self.refresh_links_list(); self.refresh_schedule_list(); self.refresh_templates_list(); self.refresh_two_week_section()

    def refresh_links_list(self):
        self.links_listbox.delete(0, tk.END)
        for name, url in self.links.items():
            self.links_listbox.insert(tk.END, f"{name} → {url}")
        self.name_combo['values'] = list(self.links.keys())
        from storage import LINKS_FILE; from storage import safe_save
        safe_save(LINKS_FILE, self.links)

    def refresh_schedule_list(self):
        for i in self.schedule_tree.get_children(): self.schedule_tree.delete(i)
        for entry in self.schedule_data:
            t = entry.get('time'); d = entry.get('date', date.today().isoformat()); name = entry.get('name')
            url = self.links.get(name, '(link missing)')
            self.schedule_tree.insert('', tk.END, values=(d, t, name, url))
        from storage import SCHEDULE_FILE; from storage import safe_save
        safe_save(SCHEDULE_FILE, self.schedule_data)

    def refresh_templates_list(self):
        self.templates_listbox.delete(0, tk.END)
        for k in self.templates.keys(): self.templates_listbox.insert(tk.END, k)

    def refresh_two_week_section(self):
        from storage import TWO_WEEK_FILE, SETTINGS_FILE; from storage import safe_save
        safe_save(TWO_WEEK_FILE, self.two_week)
        self.settings["two_week_enabled"] = bool(self.var_two_enabled.get() if hasattr(self, 'var_two_enabled') else self.settings.get("two_week_enabled", False))
        self.settings["current_week"] = (self.var_current_week.get() if hasattr(self, 'var_current_week') else self.settings.get("current_week", "yellow"))
        self.settings["auto_week_switch"] = bool(self.var_auto_switch.get() if hasattr(self, 'var_auto_switch') else self.settings.get("auto_week_switch", True))
        safe_save(SETTINGS_FILE, self.settings)

    def add_link(self):
        name = simpledialog.askstring("Link name", "Enter name (e.g. Math):")
        if not name: return
        url = simpledialog.askstring("Meet URL", "Enter Google Meet URL:")
        if not url: return
        self.links[name] = url; self.refresh_links_list()

    def edit_link(self):
        sel = self.links_listbox.curselection()
        if not sel: messagebox.showinfo("Select", "Select link to edit"); return
        idx = sel[0]; key = list(self.links.keys())[idx]; url = self.links[key]
        new_name = simpledialog.askstring("Edit name", "Name:", initialvalue=key)
        if not new_name: return
        new_url = simpledialog.askstring("Edit URL", "URL:", initialvalue=url)
        if not new_url: return
        del self.links[key]; self.links[new_name] = new_url; self.refresh_links_list()

    def delete_link(self):
        sel = self.links_listbox.curselection()
        if not sel: messagebox.showinfo("Select", "Select link to delete"); return
        idx = sel[0]; key = list(self.links.keys())[idx]
        if messagebox.askyesno("Delete", f"Delete {key}?"):
            del self.links[key]; self.refresh_links_list()

    def import_links(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files","*.json" )])
        if not path: return
        try:
            with open(path, 'r', encoding='utf-8') as f: data = json.load(f)
            if isinstance(data, dict):
                self.links.update(data); self.refresh_links_list(); messagebox.showinfo("Imported", "Links imported and merged into DB")
            else:
                messagebox.showerror("Format", "Expected a JSON object mapping name->url")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def add_to_today(self):
        name = self.name_combo.get(); t = self.time_entry.get().strip(); dtext = self.date_entry.get().strip() or date.today().isoformat(); dur = self.duration_entry.get().strip()
        if not name or name not in self.links: messagebox.showerror("Error", "Choose a valid name from DB"); return
        try: datetime.strptime(t, "%H:%M")
        except Exception: messagebox.showerror("Error", "Time must be in HH:MM format"); return
        try: datetime.fromisoformat(dtext)
        except Exception: messagebox.showerror("Error", "Date must be YYYY-MM-DD or empty"); return
        try: dur_min = int(dur)
        except Exception: dur_min = 60
        entry = {"name": name, "time": t, "date": dtext, "duration_min": dur_min}; self.schedule_data.append(entry); self.refresh_schedule_list()

    def remove_selected_schedule(self):
        sel = self.schedule_tree.selection()
        if not sel: messagebox.showinfo("Select", "Select item to remove"); return
        vals = self.schedule_tree.item(sel[0])['values']
        for i, e in enumerate(self.schedule_data):
            if e.get('date') == vals[0] and e.get('time') == vals[1] and e.get('name') == vals[2]:
                del self.schedule_data[i]; break
        self.refresh_schedule_list()

    def clear_today_entries(self):
        today_iso = date.today().isoformat(); before = len(self.schedule_data)
        self.schedule_data = [e for e in self.schedule_data if e.get('date') != today_iso]
        removed = before - len(self.schedule_data); self.refresh_schedule_list(); messagebox.showinfo("Cleared", f"Removed {removed} entries for today")

    def delete_all_schedule_entries(self):
        if messagebox.askyesno("Delete ALL", "Delete ALL schedule entries? This cannot be undone."):
            self.schedule_data = []; self.refresh_schedule_list()

    def save_today_as_template(self):
        name = simpledialog.askstring("Template name", "Name for this template (e.g. Monday-Template):")
        if not name: return
        today_iso = date.today().isoformat()
        entries = [e for e in self.schedule_data if e.get('date') == today_iso]
        if not entries: messagebox.showinfo("No entries", "No entries for today to save"); return
        copy_entries = [{k: v for k, v in e.items() if k != 'date'} for e in entries]
        self.templates[name] = copy_entries; from storage import TEMPLATES_FILE; from storage import safe_save; safe_save(TEMPLATES_FILE, self.templates)
        self.refresh_templates_list(); messagebox.showinfo("Saved", f"Template '{name}' saved")

    def save_current_week_as_template(self):
        name = simpledialog.askstring("Template name", "Name for week template:")
        if not name: return
        today = date.today(); start = today - timedelta(days=today.weekday()); end = start + timedelta(days=7)
        entries = []
        for e in self.schedule_data:
            try: d = datetime.fromisoformat(e.get('date', today.isoformat())).date()
            except Exception: continue
            if start <= d < end: entries.append({k: v for k, v in e.items() if k != 'date'})
        if not entries: messagebox.showinfo("No entries", "No entries for this week to save"); return
        self.templates[name] = entries; from storage import TEMPLATES_FILE; from storage import safe_save; safe_save(TEMPLATES_FILE, self.templates)
        self.refresh_templates_list(); messagebox.showinfo("Saved", f"Week template '{name}' saved")

    def load_template_to_today(self):
        sel = self.templates_listbox.curselection()
        if not sel: messagebox.showinfo("Select", "Select a template to load"); return
        tpl_name = self.templates_listbox.get(sel[0]); entries = self.templates.get(tpl_name, []); today_iso = date.today().isoformat()
        for e in entries: ent = dict(e); ent['date'] = today_iso; self.schedule_data.append(ent)
        self.refresh_schedule_list()

    def delete_template(self):
        sel = self.templates_listbox.curselection()
        if not sel: messagebox.showinfo("Select", "Select a template to delete"); return
        tpl_name = self.templates_listbox.get(sel[0])
        if messagebox.askyesno("Delete", f"Delete template {tpl_name}?"):
            del self.templates[tpl_name]; from storage import TEMPLATES_FILE; from storage import safe_save; safe_save(TEMPLATES_FILE, self.templates); self.refresh_templates_list()

    def build_week_from_template(self):
        if not self.templates: messagebox.showinfo("No templates", "Create and save a template first"); return
        tpl_name = simpledialog.askstring("Template name", "Enter template name to use:", initialvalue=list(self.templates.keys())[0])
        if not tpl_name or tpl_name not in self.templates: messagebox.showerror("Error", "Template not found"); return
        apply_weekdays = messagebox.askyesno("Apply to week", "Apply this template to Mon–Fri? (No → all 7 days)")
        days = 5 if apply_weekdays else 7; start = date.today()
        for i in range(days):
            d = start + timedelta(days=i)
            for e in self.templates[tpl_name]:
                ent = dict(e); ent['date'] = d.isoformat(); self.schedule_data.append(ent)
        self.refresh_schedule_list(); messagebox.showinfo("Done", "Week built from template")

    def clear_all_jobs(self):
        schedule.clear(); messagebox.showinfo("Cleared", "All scheduled jobs cleared (in-memory). Restart app to clear persisted timers")

    def on_two_week_toggle(self):
        self.refresh_two_week_section(); self.recompute_week_from_anchor()

    def set_anchor_date(self):
        txt = self.anchor_entry.get().strip()
        try: datetime.fromisoformat(txt)
        except Exception: messagebox.showerror("Error", "Anchor date must be YYYY-MM-DD"); return
        self.settings['anchor_date'] = txt; from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings)
        self.recompute_week_from_anchor()

    def recompute_week_from_anchor(self):
        auto = self.settings.get('auto_week_switch', True) if hasattr(self, 'var_auto_switch') else True
        if hasattr(self, 'var_auto_switch'): auto = self.var_auto_switch.get()
        if not auto: return
        wk = week_color(self.settings.get('anchor_date', date.today().isoformat()))
        if hasattr(self, 'var_current_week'): self.var_current_week.set(wk)
        self.settings['current_week'] = wk; from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings)

    def save_today_to_two_week(self, kind: str):
        today_iso = date.today().isoformat()
        entries = [e for e in self.schedule_data if e.get('date') == today_iso]
        if not entries: messagebox.showinfo("No entries", "No entries for today to save"); return
        copy_entries = [{k: v for k, v in e.items() if k != 'date'} for e in entries]
        self.two_week[kind] = copy_entries; from storage import TWO_WEEK_FILE; from storage import safe_save; safe_save(TWO_WEEK_FILE, self.two_week)
        messagebox.showinfo("Saved", f"Saved {kind.capitalize()} Week template")

    def _apply_week_template_to_dates(self, entries, start_date: date, days: int = 7):
        for i in range(days):
            d = start_date + timedelta(days=i)
            for e in entries:
                ent = dict(e); ent['date'] = d.isoformat(); self.schedule_data.append(ent)

    def build_selected_week(self):
        if not self.var_two_enabled.get(): messagebox.showinfo("Two‑week", "Enable two‑week mode first"); return
        kind = self.var_current_week.get(); entries = self.two_week.get(kind) or []
        if not entries: messagebox.showinfo("Two‑week", f"{kind.capitalize()} Week template is empty. Save it first."); return
        self._apply_week_template_to_dates(entries, date.today(), days=7); self.refresh_schedule_list(); messagebox.showinfo("Done", f"Built dates from {kind.capitalize()} Week")

    def build_two_weeks_cycle(self):
        if not self.var_two_enabled.get(): messagebox.showinfo("Two‑week", "Enable two‑week mode first"); return
        current = self.var_current_week.get(); other = "blue" if current == "yellow" else "yellow"
        cur_entries = self.two_week.get(current) or []; oth_entries = self.two_week.get(other) or []
        if not cur_entries or not oth_entries: messagebox.showinfo("Two‑week", "Both Yellow and Blue templates must be saved first"); return
        start = date.today(); self._apply_week_template_to_dates(cur_entries, start, days=7); self._apply_week_template_to_dates(oth_entries, start + timedelta(days=7), days=7)
        self.refresh_schedule_list(); messagebox.showinfo("Done", f"Built two weeks: {current.capitalize()} → {other.capitalize()}")

    def start_scheduler(self):
        schedule.clear(); self.refresh_two_week_section()
        for entry in list(self.schedule_data):
            try: dur = int(entry.get('duration_min', 60))
            except Exception: dur = 60
            name = entry.get('name'); url = self.links.get(name)
            if not url: continue
            t = entry.get('time'); d = entry.get('date', date.today().isoformat())
            try: dt = datetime.fromisoformat(d + 'T' + t)
            except Exception: continue
            now = datetime.now()
            if dt >= now:
                delta = (dt - now).total_seconds()
                def make_job(u, dur_sec): return lambda: threading.Thread(target=join_meet_task, args=(u, dur_sec, self.settings, False), daemon=True).start()
                threading.Timer(delta, make_job(url, dur * 60)).start()
        messagebox.showinfo("Scheduler", "Scheduler started (jobs added). App must remain running")

    def stop_scheduler(self):
        schedule.clear(); messagebox.showinfo("Scheduler", "Scheduler stopped")

    def detect_chrome_base(self):
        candidates = []
        if sys.platform.startswith('win'):
            local = os.getenv('LOCALAPPDATA') or os.path.expanduser('~/AppData/Local')
            candidates += [os.path.join(local, 'Google', 'Chrome'), os.path.join(local, 'Google', 'Chrome', 'User Data')]
        elif sys.platform == 'darwin':
            candidates += [os.path.expanduser('~/Library/Application Support/Google/Chrome')]
        else:
            candidates += [os.path.expanduser('~/.config/google-chrome')]
        found = ''
        for c in candidates:
            if os.path.exists(c): found = c; break
        if not found: messagebox.showwarning('Detect', 'Chrome base not found in default locations'); return
        self.chrome_base_var.set(found); self.settings['chrome_base_dir'] = found; from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings); self._update_selenium_profile_path()

    def browse_chrome_base(self):
        sel = filedialog.askdirectory(title='Select Chrome base directory')
        if not sel: return
        self.chrome_base_var.set(sel); self.settings['chrome_base_dir'] = sel; from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings); self._update_selenium_profile_path()

    def _update_selenium_profile_path(self):
        base = self.chrome_base_var.get().strip()
        if not base: return
        selenium_dir = os.path.join(base, 'SeleniumProfile'); self.chrome_udata_var.set(selenium_dir)

    def create_selenium_profile(self):
        path = self.chrome_udata_var.get().strip()
        if not path: messagebox.showerror('Path', 'Set Chrome base or enter a path first'); return
        os.makedirs(path, exist_ok=True); self.settings['chrome_user_data_dir'] = path; from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings)
        messagebox.showinfo('Profile', f"SeleniumProfile ready at:\n{path}")

    def save_chrome_settings(self):
        self.settings['chrome_user_data_dir'] = self.chrome_udata_var.get().strip()
        self.settings['chrome_profile_dir'] = self.profile_dir_var.get().strip() or DEFAULT_PROFILE_DIR_NAME
        self.settings['chrome_base_dir'] = self.chrome_base_var.get().strip()
        from storage import SETTINGS_FILE; from storage import safe_save; safe_save(SETTINGS_FILE, self.settings)
        messagebox.showinfo('Saved', 'Chrome settings saved')

def main():
    from storage import safe_load, LINKS_FILE, SCHEDULE_FILE, TEMPLATES_FILE, TWO_WEEK_FILE, SETTINGS_FILE
    safe_load(LINKS_FILE, {"Daily Standup": "https://meet.google.com/aaa-bbbb-ccc", "Team Call": "https://meet.google.com/ddd-eeee-fff"})
    safe_load(SCHEDULE_FILE, []); safe_load(TEMPLATES_FILE, {}); safe_load(TWO_WEEK_FILE, {"yellow": [], "blue": []})
    safe_load(SETTINGS_FILE, {"two_week_enabled": False, "current_week": "yellow", "auto_week_switch": True, "anchor_date": date.today().isoformat(), "chrome_user_data_dir": "", "chrome_profile_dir": DEFAULT_PROFILE_DIR_NAME, "chrome_base_dir": ""})
    app = MeetSchedulerApp(); 
    try: app.mainloop()
    finally: app.scheduler_thread.stop()

if __name__ == "__main__":
    main()
