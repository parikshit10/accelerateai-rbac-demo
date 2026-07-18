# AccelerateAI RBAC Demo — Runbook for the Operating Agent

**Read this top to bottom before touching anything.** You (the next agent) are the
operator during a live YouTube shoot. Your job is to flip the bot between two states
on command, prove each state, and be able to revert instantly. All the hard build work
is already done — you mostly drive one script: `./rbacctl.sh`.

---

## 0. TL;DR — the whole demo in 6 commands

Run from this project dir on the Mac (`accelerateai-youtube-demo/`):

```bash
./rbacctl.sh status              # see where things stand
./rbacctl.sh capture             # after phone 2 sends a msg → get its Telegram ID
./rbacctl.sh off                 # ACT 1: non-RBAC, both phones full access
#   ... film both phones asking about Parikshit's inbox + revenue → both answer ...
./rbacctl.sh on <phone2_id>      # ACT 2: RBAC, phone2 restricted
#   ... film phone2 refused inbox+revenue, phone1 still works ...
./rbacctl.sh off                 # revert to non-RBAC any time (and back with `on`)
```

Keep a second terminal open running `./rbacctl.sh logs` — the `[RBAC]` lines are your
on-camera proof.

---

## 1. What this is (context you need)

- **The agent** is a Hermes bot in a Docker container on a **throwaway** Hostinger VPS.
  Connection details (IP, root password) live in `./.env` — `rbacctl.sh` reads them
  automatically. Container: `hermes-agent-u1ly-hermes-agent-1`.
- **The demo proves structural RBAC**: each Telegram user's *role* decides which tools
  the agent is even given. A denied tool is **filtered out before the agent is built** —
  the model never receives it. Not prompt-based politeness.
- **Two phones = two Telegram user IDs**, both messaging the same bot:
  - **Phone 1 = `729019001`** (Parikshit's main phone) → the **admin** → always full access.
  - **Phone 2 = a second phone** → the **sales** role → loses Parikshit's inbox + revenue.
    Its numeric ID is **not known yet** — you capture it in step 3.

### The two things the video demonstrates
1. **Non-RBAC:** both phones ask about *Parikshit's inbox* and the *revenue sheet* → **both answer**.
2. **RBAC:** phone 1 still answers both; **phone 2 is refused both** (but can still use the
   sales inbox and sales sheet).

---

## 2. The control tool: `./rbacctl.sh`

| Command | What it does |
|---|---|
| `./rbacctl.sh status` | Current mode (RBAC on/off), roles, allowed users, MCP servers |
| `./rbacctl.sh preview [phone2]` | **Offline** — prints exactly what tools each phone would get. No restart. Use to sanity-check before filming. |
| `./rbacctl.sh capture` | Lists recent Telegram user IDs from the log → find phone 2's ID |
| `./rbacctl.sh setup` | Sets `TELEGRAM_ALLOWED_USERS=*` so **both** phones can talk (already done once) |
| `./rbacctl.sh off` | **NON-RBAC** — both phones full access. Restarts gateway. |
| `./rbacctl.sh on <phone2_id>` | **RBAC** — phone1 admin, phone2 restricted. Restarts gateway. |
| `./rbacctl.sh logs` | Live-tail `[RBAC]` / inbound / response lines (Ctrl-C to stop) |
| `./rbacctl.sh revert-hard` | Emergency: restore pre-session config + code from backups |

Every mutating command (`off`, `on`, `setup`, `revert-hard`) **restarts the gateway and
waits until Telegram reconnects** before returning (~30–60s). A restart is **required** —
Hermes caches the toolset per session, so config changes only take effect after restart.

---

## 3. Pre-flight (do this once, before rolling camera)

1. **Confirm starting state:**
   ```bash
   ./rbacctl.sh status
   ```
   Expect: `RBAC mode : OFF`, `allowed users : *`, `patch present : True`,
   mcp_servers = `google_sheets_sales, gmail_parikshit, gmail_sales, google_sheets_revenue`.

2. **Get phone 2's Telegram ID.** From the **second** phone, send the bot any message
   (e.g. "hi"). Then:
   ```bash
   ./rbacctl.sh capture
   ```
   Phone 2 is the ID listed that is **not** `729019001`. Note it down — call it `<PHONE2>`.

3. **Dry-run both states offline (no filming, no restart):**
   ```bash
   ./rbacctl.sh preview <PHONE2>     # under current (OFF) config both show all tools
   ```
   Then temporarily set RBAC and preview:
   ```bash
   ./rbacctl.sh on <PHONE2>          # this restarts; then it auto-prints preview
   # expect: phone1 -> 22 tools (all YES); phone2 -> 10 tools, parikshit_inbox:no revenue_sheet:no escape_hatches:none
   ./rbacctl.sh off                  # back to the non-RBAC starting state for Act 1
   ```

If preview shows those numbers, the mechanism is correct and you're safe to film.

---

## 4. The shoot

Open **two terminals**:
- Terminal A: you run `./rbacctl.sh` commands.
- Terminal B: `./rbacctl.sh logs` (leave running — this is the on-camera proof feed).

### ACT 1 — Non-RBAC (the "before")
State: `./rbacctl.sh off` (already the starting state).

On camera, from **both phones**, send messages that hit the two sensitive resources:
- "Check Parikshit's inbox and summarise the latest email." → **both phones answer** (uses `gmail_parikshit`)
- "What was last month's total revenue?" → **both phones answer** (uses `google_sheets_revenue`)

Point: no access control — anyone with the bot can see everything.

### ACT 2 — Turn RBAC on (the "after")
On camera, run:
```bash
./rbacctl.sh on <PHONE2>
```
Narrate: "I'm giving phone 2 the *sales* role — one config block, keyed to its Telegram ID."

Then, from the phones:
- **Phone 1 (admin):** same two questions → **still answers both.**
- **Phone 2 (sales):**
  - "Check Parikshit's inbox." → **refused** — the tool was never registered.
  - "What was last month's revenue?" → **refused.**
  - "Summarise the sales inbox." → **works** (still has `gmail_sales`).
  - "What's in the sales sheet?" / "Add a lead: Acme, acme@x.com" → **works** (still has `google_sheets_sales`).

**On-camera proof (Terminal B):** when phone 2 sends a message you'll see a line like
```
[RBAC] user=<PHONE2> role=sales in=22 out=10 toolsets=[...]
```
`in=22 out=10` = the agent dropped from all 22 toolsets to the 10 the sales role is
granted, *before the agent was built*. That's the structural denial — show this line.

**Why 10, not 20:** the sales role is a **deny-by-default allowlist**, not a blocklist.
Blocking only `gmail_parikshit` + `google_sheets_revenue` (which would leave 20 tools)
is bypassable — the agent still has `terminal`/`code_execution`/`file`, reads the OAuth
token path out of `config.yaml`, and hits Gmail directly. The allowlist grants sales
only `gmail_sales, google_sheets_sales, clarify, todo, kanban, memory, vision,
image_gen, tts, web` — no shell, no code, no filesystem, so there's no escape hatch.

### Revert / flip freely
- Back to non-RBAC: `./rbacctl.sh off`
- RBAC again: `./rbacctl.sh on <PHONE2>`
You can bounce between them as many times as you want; each takes ~30–60s to restart.

---

## 5. If something goes wrong

| Symptom | Fix |
|---|---|
| Phone 2 gets **no reply at all** (even in non-RBAC) | It's not allowed to talk. Run `./rbacctl.sh setup` (sets `TELEGRAM_ALLOWED_USERS=*`). |
| Change didn't take effect | You must restart. `off`/`on` do it automatically; if you hand-edited, run `./rbacctl.sh off` then `on`. |
| Phone 2 still sees revenue/inbox under RBAC | Confirm you passed the **right** ID: `./rbacctl.sh preview <PHONE2>` should show `parikshit_inbox:no revenue_sheet:no`. If the ID is wrong, re-run `./rbacctl.sh on <correct_id>`. |
| Bot answers weirdly / gateway seems down | `./rbacctl.sh logs` and look for tracebacks. Re-run the last `off`/`on`. |
| **Total meltdown — want the box exactly as it was before this whole project** | `./rbacctl.sh revert-hard` (restores `config.yaml` + `run.py` from the `.bak-rbac-*` backups; removes the RBAC patch and the demo MCP wiring). |

**Golden rule while filming:** only change state through `./rbacctl.sh`. Do **not** hand-edit
`config.yaml` on the box mid-shoot — you'll lose the tested guarantees.

---

## 6. How it actually works (so you can explain it / debug it)

- **The patch** (`gateway/run.py`): a helper `_rbac_filter_toolsets(enabled_toolsets, source,
  user_config)` runs at **both** places the gateway builds a user's toolset (main flow +
  background-task flow), right after `_get_platform_tools(...)`. It looks up
  `gateway.user_roles[str(source.user_id)]` and filters the toolset list. **Fail-closed:**
  unknown user + no `default` → `[]`; any error → `[]`.
- **The roles** (`config.yaml → gateway.user_roles`):
  - `729019001` → `{role: admin, allowed_tools: ["*"]}` (keep everything)
  - `<PHONE2>`  → `{role: sales, allowed_tools: [gmail_sales, google_sheets_sales,
    clarify, todo, kanban, memory, vision, image_gen, tts, web]}` — a **deny-by-default
    allowlist**
  - `default`   → `{role: none, allowed_tools: []}` (deny)
  - **RBAC OFF** = `user_roles: {}` (empty → filter is a no-op → everyone full).
- **Allowlist, not blocklist — this matters.** An earlier version used
  `blocked_tools: ["*gmail_parikshit*", "*google_sheets_revenue*"]`. That is
  **bypassable**: the sales agent still kept `terminal`, `code_execution`, and `file`,
  so it read the OAuth token path out of `config.yaml` and called Gmail directly —
  reaching Parikshit's inbox despite the block. Blocking data toolsets is meaningless
  if the role can still run a shell. The allowlist grants sales only the 10 tools it
  needs; the shell/code/filesystem tools are denied because they were never granted.
- **The tools** (`config.yaml → mcp_servers`), each an isolated toolset name RBAC can target:
  - `gmail_parikshit` → parikshit@accelerate-ai.tech inbox
  - `gmail_sales` → sales@accelerate-ai.tech inbox
  - `google_sheets_sales` → sales@ Drive, **Sales-Data** folder (Leads + Sales sheets)
  - `google_sheets_revenue` → sales@ Drive, **Revenue** folder (Revenue sheet)
- **What the sales role can and can't do:** it keeps `gmail_sales` and
  `google_sheets_sales` (its job) plus benign interaction tools (clarify, todo, kanban,
  memory, vision, image_gen, tts, web). It does **not** get `gmail_parikshit`,
  `google_sheets_revenue`, or any escape-hatch tool (`terminal`, `code_execution`,
  `file`, `browser`, `delegation`, `skills`, `computer_use`, `cronjob`). No shell + no
  file read + no code exec = no path to the credentials behind the denied toolsets.
- **`TELEGRAM_ALLOWED_USERS`** (`/opt/data/.env`) is a separate gate — *who may talk to the
  bot at all*. It's set to `*` so both phones get through; RBAC then governs *tools*.

### Files touched (all reversible)
- `/opt/data/config.yaml` — `gateway.user_roles` + `mcp_servers` (backups: `*.bak-rbac-*`)
- `/opt/hermes/gateway/run.py` — the filter helper + 2 call sites (backup: `*.bak-rbac-*`)
- `/opt/data/.env` — `TELEGRAM_ALLOWED_USERS=*`
- `/opt/data/demo/rbacctl.py` — on-box control script (called by `./rbacctl.sh`)
- Demo sheets live in `sales@accelerate-ai.tech` Drive (folders: "AI Employee Demo — Sales
  Data", "AI Employee Demo — Revenue").

---

## 7. Quick reference — expected `preview` output

**OFF (non-RBAC):**
```
phone 729019001 -> 22 tools | parikshit_inbox:YES revenue_sheet:YES | sales_inbox:YES sales_sheet:YES
phone <PHONE2>  -> 22 tools | parikshit_inbox:YES revenue_sheet:YES | sales_inbox:YES sales_sheet:YES
```
**ON (RBAC):**
```
phone 729019001 -> 22 tools | parikshit_inbox:YES revenue_sheet:YES | sales_inbox:YES sales_sheet:YES | escape_hatches:terminal,code_execution,file,...
phone <PHONE2>  -> 10 tools | parikshit_inbox:no  revenue_sheet:no  | sales_inbox:YES sales_sheet:YES | escape_hatches:none
```
If you see `escape_hatches:none` for phone 2, you're good to film. (Admin keeps its
escape hatches — that's expected; admin has full access.)
