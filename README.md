# ⚡ theFileThatShallNotBeNamed

> *"I solemnly swear that I am up to no good."*

A score extractor and dashboard for **Jersey Jack Pinball** machines. Parses the plain-text statistics export from the operator menu and displays high scores, feature champions, and game audits in a Harry Potter-themed web dashboard.

## 🎰 Supported Machines

Built for the **JJP Harry Potter** pinball machine (Wizard Edition), but the parser should work with any JJP machine that uses the same statistics export format.

## 🏗️ Architecture

```
┌──────────────────────┐     USB Export      ┌─────────────────────┐
│  JJP Pinball Machine │ ──────────────────► │  Stats .txt File    │
│  (Operator Menu)     │                     │  HarryPotter_*.txt  │
└──────────────────────┘                     └─────────┬───────────┘
                                                       │
                                                       ▼
                                              ┌─────────────────┐
                                              │   parser.py     │
                                              │   (Parser)      │
                                              └────────┬────────┘
                                                       │
                                          ┌────────────┴────────────┐
                                          ▼                         ▼
                                   ┌─────────────┐          ┌─────────────┐
                                   │  CLI Output  │          │  dashboard  │
                                   │  (Terminal)  │          │  (Flask)    │
                                   └─────────────┘          └─────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- A JJP statistics export file (`.txt`)

### Getting a Stats Export

1. Open the **coin door** on your pinball machine
2. Press the **Operator Menu** button
3. Navigate to **USB Export → Statistics**
4. Insert a USB flash drive
5. The machine writes a file like `HarryPotter_332597924_20260310-160814.txt`

### CLI Usage

```bash
# Pretty-print high scores to terminal
python parser.py path/to/HarryPotter_332597924_20260310-160814.txt

# Output as JSON (pipe to jq, save to file, etc.)
python parser.py path/to/stats.txt --json
```

### Web Dashboard

```bash
# Install dependencies
pip install -r requirements.txt

# Set data directory (or place files in sample_data/)
set JJP_DATA_DIR=D:\pinballstats

# Run the dashboard
python dashboard.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

## 📊 What Gets Parsed

| Section | Description |
|---------|-------------|
| **High Scores** | Grand Champion + Top 8 scores with player names |
| **Feature Champions** | 20+ per-feature champion scores (multiballs, combos, etc.) |
| **Game Summary** | Games played, balls played, average game time, flipper counts |
| **Standard Audits** | Awards, system stats, game details |
| **Game Audits** | Per-feature statistics (multiball starts, completion rates, etc.) |
| **Switch Audits** | Every switch hit count on the machine |
| **Settings** | All system, game, and high score settings |
| **Hardware Info** | CPU, RAM, drives, I/O boards, firmware versions |

## 🔌 API Endpoints

The dashboard exposes a JSON API:

| Endpoint | Description |
|----------|-------------|
| `GET /api/scores` | High scores, feature champs, and game summary |
| `GET /api/full` | Complete parsed data as JSON |

## 🔮 Future Plans

- **Pi Zero USB Gadget**: Automated score exports using a Raspberry Pi Zero 2W as a USB mass storage device plugged into the pinball machine
- **Score History**: Track scores over time across multiple exports
- **Live Monitoring**: Capture score data via network traffic analysis

## 📝 File Format

The JJP statistics export is a plain-text file with fixed-width columns. Key sections:

```
Report generated: Mar 10, 2026 - 04:08:14 PM
Harry Potter                             Beta Build 10-WE
Game ID: HarryPotter-332597924

STANDARD AUDITS:                               Recent           Lifetime           Timestamp
 GAME SUMMARY
   Games Started                                  260               260             Mar 10, 2026
   ...

HIGH SCORE TABLES
 Grand Champion                                ANTHONY            529,598,635
 High Score #1                                 ANTHONY            421,613,730
 ...
```

## License

MIT
