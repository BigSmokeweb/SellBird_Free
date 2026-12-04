# SellBird Free

An open-source, zero-subscription outreach and lead-discovery setup built on **[Sellbird](https://github.com/ethanplusai/sellbird)** by [@ethanplusai](https://github.com/ethanplusai).

> **Upstream Credit & License**
> This repository is derived from **[ethanplusai/sellbird](https://github.com/ethanplusai/sellbird)** ([sellbird.ai](https://sellbird.ai)), licensed under **AGPL-3.0** ([LICENSE](LICENSE), [NOTICE](NOTICE)). All core architecture, prospecting pipeline, dashboard, and skills belong to the original Sellbird project and its contributors.

---

## What's different in this setup

- **Local AI Brain (`ollama`)** — Configured in `sellbird.yaml` (`brain.provider: ollama`, default model `qwen2.5:7b`) so `sellbird run` and `sellbird train` can run locally with [Ollama](https://ollama.com) instead of a paid Claude or ChatGPT subscription.
- **Zero-key Discovery Option (`duckduckgo`)** — Added a `duckduckgo` discovery provider alongside `osm` (OpenStreetMap), `serper`, and `tinyfish`. *(Note: `duckduckgo` may hit HTTP 202 anti-bot challenges depending on network; `serper` and `tinyfish` offer free no-card tiers.)*
- **One-Click Windows Launcher** — [scripts/sellbird_launcher.py](scripts/sellbird_launcher.py) (buildable into `SellBirdSetup.exe`) automates `.venv` creation, dependency installation, `.env` initialization, free signal confirmation, Ollama startup, and launching the dashboard.

---

## Quick Start (Windows)

### Option A: One-click launcher
If you have `SellBirdSetup.exe` in the repo root, double-click it. To build it yourself:

```powershell
.\.venv\Scripts\pip.exe install pyinstaller
.\.venv\Scripts\pyinstaller.exe --onefile --console --distpath . --workpath build\pyinstaller --specpath build\pyinstaller --name SellBirdSetup scripts\sellbird_launcher.py
```

### Option B: Manual setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env
```

1. **Edit `sellbird.yaml`** with your `persona`, `product`, and `icp` (industries, titles, geography).
2. **Confirm free website signals**:
   ```powershell
   sellbird signals --confirm free
   ```
3. **Discover businesses & profile their websites**:
   ```powershell
   sellbird discover --provider osm        # free, no key (OpenStreetMap)
   sellbird discover --provider serper     # free 2,500 queries (SERPER_API_KEY in .env)
   sellbird discover --provider tinyfish   # free 500/hr (TINYFISH_API_KEY in .env)
   ```
4. **Open the dashboard or export to CSV**:
   ```powershell
   sellbird dashboard                      # http://127.0.0.1:5555
   sellbird companies                      # export discovered companies + signals
   sellbird export --all                   # export prospects
   ```

---

## Running the AI Loop for Free (Ollama)

1. Install [Ollama](https://ollama.com) and pull the model configured in `sellbird.yaml`:
   ```powershell
   ollama pull qwen2.5:7b
   ```
2. *(Optional)* Add a free email verifier key in `.env` (`REOON_API_KEY` or `ZEROBOUNCE_API_KEY`) and configure your sending mailbox (`gmail`, `microsoft`, or `smtp`).
3. Start the loop:
   ```powershell
   sellbird run
   ```
   *(By default `require_approval: true`, so all drafted emails wait in the Outbox for your approval before sending.)*

---

## Credits

- **Original Project**: [https://github.com/ethanplusai/sellbird](https://github.com/ethanplusai/sellbird) ([sellbird.ai](https://sellbird.ai))
- **License**: [AGPL-3.0](LICENSE)
