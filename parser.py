"""
JJP Pinball Stats Parser
Parses the plain-text statistics export from Jersey Jack Pinball machines.
Tested with Harry Potter (Wizard Edition) firmware Beta Build 10-WE.
"""

import re
import json
import sys
import os
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path


@dataclass
class MachineInfo:
    game: str = ""
    build: str = ""
    game_id: str = ""
    dongle_id: str = ""
    serial: str = ""
    country: str = ""
    model: str = ""
    report_date: str = ""


@dataclass
class HighScore:
    rank: str  # "Grand Champion", "High Score #1", etc.
    name: str
    score: int


@dataclass
class FeatureChamp:
    feature: str  # e.g. "Golden Trio Multiball"
    name: str
    score: int


@dataclass
class AuditEntry:
    name: str
    recent: str
    lifetime: str
    timestamp: str = ""
    description: str = ""


@dataclass
class SettingEntry:
    name: str
    current: str
    default: str
    description: str = ""


@dataclass
class PinballStats:
    machine: MachineInfo = field(default_factory=MachineInfo)
    high_scores: list = field(default_factory=list)
    feature_champs: list = field(default_factory=list)
    standard_audits: dict = field(default_factory=dict)
    game_audits: dict = field(default_factory=dict)
    earnings_audits: dict = field(default_factory=dict)
    switch_audits: dict = field(default_factory=dict)
    settings: dict = field(default_factory=dict)
    high_score_settings: dict = field(default_factory=dict)
    hardware_info: list = field(default_factory=list)


def parse_number(s: str) -> int:
    """Parse a number string, removing commas."""
    s = s.strip().replace(",", "")
    try:
        return int(s)
    except ValueError:
        return 0


def parse_stats_file(filepath: str) -> PinballStats:
    """Parse a JJP statistics export text file."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    stats = PinballStats()
    current_section = None
    current_subsection = None
    i = 0

    while i < len(lines):
        line = lines[i].rstrip("\n")
        stripped = line.strip()

        # Skip blank lines
        if not stripped:
            i += 1
            continue

        # --- Header lines ---
        if i == 0 and stripped.startswith("Report generated:"):
            stats.machine.report_date = stripped.replace("Report generated:", "").strip()
            i += 1
            continue

        if i == 1 and not stripped.startswith(("STANDARD", "EARNINGS", "GAME", "HIGH")):
            # Game title line, e.g. "Harry Potter                             Beta Build 10-WE"
            parts = re.split(r"\s{3,}", stripped)
            stats.machine.game = parts[0].strip() if parts else stripped
            stats.machine.build = parts[1].strip() if len(parts) > 1 else ""
            i += 1
            continue

        if stripped.startswith("Game ID:"):
            stats.machine.game_id = stripped.replace("Game ID:", "").strip()
            i += 1
            continue

        if stripped.startswith("Dongle ID"):
            m = re.match(
                r"Dongle ID\s+(\d+),\s*Serial\s+(\d+),\s*country\s+\d+\s*\((\w+)\).*model\s+\d+\s*\(([^)]+)\)",
                stripped,
            )
            if m:
                stats.machine.dongle_id = m.group(1)
                stats.machine.serial = m.group(2)
                stats.machine.country = m.group(3)
                stats.machine.model = m.group(4)
            i += 1
            continue

        # --- Major sections ---
        if stripped.startswith("STANDARD AUDITS:"):
            current_section = "standard_audits"
            i += 1
            continue
        if stripped.startswith("EARNINGS AUDITS:"):
            current_section = "earnings_audits"
            i += 1
            continue
        if stripped.startswith("GAME AUDITS:"):
            current_section = "game_audits"
            i += 1
            continue
        if stripped.startswith("SWITCH AUDITS:"):
            current_section = "switch_audits"
            i += 1
            continue
        if stripped.startswith("SYSTEM SETTINGS:"):
            current_section = "system_settings"
            i += 1
            continue
        if stripped.startswith("GAME SETTINGS:"):
            current_section = "game_settings"
            i += 1
            continue
        if stripped.startswith("HIGH SCORE SETTINGS:"):
            current_section = "high_score_settings"
            i += 1
            continue
        if stripped == "HIGH SCORE TABLES":
            current_section = "high_score_tables"
            i += 1
            continue
        if stripped.startswith("ERROR TRAPS"):
            current_section = "error_traps"
            i += 1
            continue
        if stripped == "HARDWARE INFO":
            current_section = "hardware_info"
            i += 1
            continue

        # --- Subsection headers (indented with one space, ALL CAPS) ---
        if current_section in (
            "standard_audits",
            "game_audits",
            "earnings_audits",
            "switch_audits",
        ):
            # Subsection: line starts with exactly 1 space then uppercase
            if re.match(r"^ [A-Z][A-Z /\-&.'()]+$", line):
                current_subsection = stripped
                target = getattr(stats, current_section)
                if current_subsection not in target:
                    target[current_subsection] = []
                i += 1
                continue

            # Audit data line: indented with spaces, has name + numbers
            if re.match(r"^\s{4}", line) and current_subsection:
                entry = _parse_audit_line(stripped)
                if entry:
                    target = getattr(stats, current_section)
                    if current_subsection not in target:
                        target[current_subsection] = []
                    target[current_subsection].append(entry)
                i += 1
                continue

        # --- Settings sections ---
        if current_section in ("system_settings", "game_settings", "high_score_settings"):
            if re.match(r"^ [A-Z][A-Z /\-&.'()]+$", line):
                current_subsection = stripped
                target = (
                    stats.settings if current_section != "high_score_settings" else stats.high_score_settings
                )
                if current_subsection not in target:
                    target[current_subsection] = []
                i += 1
                continue

            if re.match(r"^\s{3}", line) and current_subsection:
                entry = _parse_setting_line(stripped)
                if entry:
                    target = (
                        stats.settings
                        if current_section != "high_score_settings"
                        else stats.high_score_settings
                    )
                    if current_subsection not in target:
                        target[current_subsection] = []
                    target[current_subsection].append(entry)
                i += 1
                continue

        # --- High score tables ---
        if current_section == "high_score_tables":
            # Grand Champion or High Score #N
            hs_match = re.match(
                r"^\s*(Grand Champion|High Score #\d+)\s{2,}(\S.*?\S)\s{2,}([\d,]+)\s*$",
                line,
            )
            if hs_match:
                stats.high_scores.append(
                    HighScore(
                        rank=hs_match.group(1).strip(),
                        name=hs_match.group(2).strip(),
                        score=parse_number(hs_match.group(3)),
                    )
                )
                i += 1
                continue

            # Feature champ lines
            champ_match = re.match(
                r"^\s*(.+?Champ)\s{2,}(\S.*?\S)\s{2,}([\d,]+)\s*$", line
            )
            if champ_match:
                stats.feature_champs.append(
                    FeatureChamp(
                        feature=champ_match.group(1).strip().replace(" Champ", ""),
                        name=champ_match.group(2).strip(),
                        score=parse_number(champ_match.group(3)),
                    )
                )
                i += 1
                continue

        # --- Hardware info ---
        if current_section == "hardware_info":
            stats.hardware_info.append(stripped)
            i += 1
            continue

        # --- Error traps: skip ---
        if current_section == "error_traps":
            i += 1
            continue

        i += 1

    return stats


def _parse_audit_line(line: str) -> Optional[dict]:
    """Parse an audit data line like:
    Games Started                                  260                           260                   Mar 10, 2026 - 03:10:16 PM
    """
    # Pattern: name (2+ spaces) recent_value [(%)] (2+ spaces) lifetime_value [(%)] (optional timestamp/desc)
    m = re.match(
        r"^(.+?)\s{2,}([\d,.]+(?:\s+\w+)?)\s*(?:\([\d%]+\))?\s{2,}([\d,.]+(?:\s+\w+)?)\s*(?:\([\d%]+\))?\s*(.*?)$",
        line,
    )
    if m:
        return {
            "name": m.group(1).strip(),
            "recent": m.group(2).strip(),
            "lifetime": m.group(3).strip(),
            "extra": m.group(4).strip(),
        }

    # Simpler pattern for lines with just name + one value
    m2 = re.match(r"^(.+?)\s{2,}([\d,.]+(?:\s+\w+)?)\s*$", line)
    if m2:
        return {
            "name": m2.group(1).strip(),
            "recent": m2.group(2).strip(),
            "lifetime": m2.group(2).strip(),
            "extra": "",
        }

    return None


def _parse_setting_line(line: str) -> Optional[dict]:
    """Parse a setting line like:
    Balls Per Game                                        3                   3    How many balls a player gets to play
    """
    m = re.match(r"^(.+?)\s{2,}(\S+(?:\s\S+)*?)\s{2,}(\S+(?:\s\S+)*?)\s{2,}(.+)$", line)
    if m:
        return {
            "name": m.group(1).strip(),
            "current": m.group(2).strip(),
            "default": m.group(3).strip(),
            "description": m.group(4).strip(),
        }

    # Setting with no description
    m2 = re.match(r"^(.+?)\s{2,}(\S+(?:\s\S+)*?)\s{2,}(\S+(?:\s\S+)*?)\s*$", line)
    if m2:
        return {
            "name": m2.group(1).strip(),
            "current": m2.group(2).strip(),
            "default": m2.group(3).strip(),
            "description": "",
        }

    return None


def get_game_summary(stats: PinballStats) -> dict:
    """Extract key game summary stats."""
    summary = {}
    if "GAME SUMMARY" in stats.standard_audits:
        for entry in stats.standard_audits["GAME SUMMARY"]:
            summary[entry["name"]] = entry["lifetime"]
    return summary


def to_json(stats: PinballStats) -> str:
    """Convert parsed stats to JSON."""
    data = {
        "machine": asdict(stats.machine),
        "high_scores": [asdict(hs) for hs in stats.high_scores],
        "feature_champs": [asdict(fc) for fc in stats.feature_champs],
        "game_summary": get_game_summary(stats),
        "standard_audits": stats.standard_audits,
        "game_audits": stats.game_audits,
        "earnings_audits": stats.earnings_audits,
        "switch_audits": stats.switch_audits,
        "settings": stats.settings,
        "high_score_settings": stats.high_score_settings,
        "hardware_info": stats.hardware_info,
    }
    return json.dumps(data, indent=2)


def print_high_scores(stats: PinballStats):
    """Pretty-print the high score tables."""
    print(f"\n⚡ {stats.machine.game} — {stats.machine.model} ⚡")
    print(f"   Serial: {stats.machine.dongle_id}  |  Build: {stats.machine.build}")
    print(f"   Report: {stats.machine.report_date}")
    print()

    summary = get_game_summary(stats)
    if summary:
        print(f"   🎮 Games Played: {summary.get('Games Played', '?')}  |  "
              f"🔴 Balls Played: {summary.get('Balls Played', '?')}  |  "
              f"⏱️  Avg Game: {summary.get('Average Game Time', '?')}")
        print()

    print("   🏆 HIGH SCORE TABLE")
    print("   " + "═" * 55)
    for hs in stats.high_scores:
        rank_display = hs.rank.replace("High Score ", "")
        if hs.rank == "Grand Champion":
            rank_display = "👑 GC"
            print(f"   {rank_display:>8}  {hs.name:<20} {hs.score:>15,}")
        else:
            print(f"   {rank_display:>8}  {hs.name:<20} {hs.score:>15,}")
    print("   " + "═" * 55)
    print()

    if stats.feature_champs:
        print("   🏅 FEATURE CHAMPIONS")
        print("   " + "─" * 55)
        for fc in stats.feature_champs:
            print(f"   {fc.feature:<40} {fc.name:<15} {fc.score:>10,}")
        print()


def main():
    if len(sys.argv) < 2:
        print("Usage: python parser.py <stats_file.txt> [--json]")
        print()
        print("  Parses JJP pinball statistics export files.")
        print("  Use --json to output as JSON instead of formatted text.")
        sys.exit(1)

    filepath = sys.argv[1]
    output_json = "--json" in sys.argv

    if not os.path.exists(filepath):
        print(f"Error: File not found: {filepath}")
        sys.exit(1)

    stats = parse_stats_file(filepath)

    if output_json:
        print(to_json(stats))
    else:
        print_high_scores(stats)


if __name__ == "__main__":
    main()
