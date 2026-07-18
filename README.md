# Structural RBAC for an AI Agent

A small, auditable demo of **role-based access control that operates on the agent's
toolset itself** — not on prompt-based politeness.

Each user's *role* decides which tools the agent is even given. A denied tool is
**filtered out before the agent is built**, so the model never receives it and cannot
be talked into using it. This repo is the companion to the AccelerateAI walkthrough
video.

## The idea in one line

> Two people message the same AI agent. One is an admin and sees everything; the other
> is "sales" and structurally cannot touch the CEO's inbox or the revenue sheet —
> because those tools were never handed to their agent.

## The demo

The agent (a [Hermes](https://github.com/) bot) is wired to four isolated toolsets:

| Toolset | What it exposes |
|---|---|
| `gmail_parikshit` | Parikshit's inbox |
| `gmail_sales` | the shared sales inbox |
| `google_sheets_sales` | the sales data (Leads + Sales sheets) |
| `google_sheets_revenue` | the revenue sheet |

Two phones message the bot, each a distinct Telegram user id:

- **Phone 1 (`admin`)** → keeps all four toolsets.
- **Phone 2 (`sales`)** → keeps the two sales toolsets, **loses** `gmail_parikshit`
  and `google_sheets_revenue`.

**Before (RBAC off):** both phones can read Parikshit's inbox and the revenue sheet.
**After (RBAC on):** Phone 2 is refused both, but still uses the sales inbox and sheet.

## How it works

Two moving parts:

1. **The patch** — [`rbac-patch.diff`](rbac-patch.diff). A helper,
   `_rbac_filter_toolsets(enabled_toolsets, source, user_config)`, runs at both places
   the gateway builds a user's toolset, right after the platform tools are resolved.
   It looks up the user's role in `gateway.user_roles` and filters the toolset list.
   It is **fail-closed**: an unknown user with no `default` role, or any exception,
   yields an empty toolset (`[]`).

2. **The policy** — [`config-snippet.yaml`](config-snippet.yaml). The
   `gateway.user_roles` block keyed to each Telegram user id:
   - admin → `allowed_tools: ['*']`
   - sales → an **allowlist** of exactly the toolsets its job needs (sales inbox,
     sales sheet, and a handful of benign interaction tools)
   - default → `allowed_tools: []` (deny)
   - **RBAC off** = `user_roles: {}` (empty → the filter is a no-op → everyone full).

### Why an allowlist, not a blocklist (the important part)

The naive first cut was `blocked_tools: ['*gmail_parikshit*', '*google_sheets_revenue*']`
— block the two sensitive data toolsets. **That is bypassable.** The agent also holds
general-purpose tools — `terminal`, `code_execution`, `file`, `browser` — and it will
use them: read the OAuth token path out of `config.yaml` with `file`, then call the
Gmail API directly from `code_execution`. The blocked toolset is irrelevant when the
role can still run a shell.

The fix is **deny-by-default**: grant the sales role *only* the toolsets it needs and
deny everything else — including the shell, code execution, and filesystem — by never
granting it. A blocklist asks "did I remember to ban every dangerous tool?"; an
allowlist asks "does this role actually need this tool?" Only the second is safe.

> **Lesson:** structural RBAC on named toolsets is necessary but not sufficient on its
> own. If a role keeps any tool that can read files or execute code, it can reach the
> credentials behind every other tool. Allowlist the roles that shouldn't have an
> escape hatch.

The proof line, emitted on every message:

```
[RBAC] user=<id> role=sales in=22 out=10 toolsets=[...]
```

`in=22 out=10` = the agent went from all 22 toolsets down to the 10 the sales role is
granted, *before the agent was built*. That is the structural denial.

## Files

| File | What it is |
|---|---|
| [`rbac-patch.diff`](rbac-patch.diff) | The exact gateway code change (2 call sites + a 34-line fail-closed filter) |
| [`config-snippet.yaml`](config-snippet.yaml) | Sanitized `user_roles` + `mcp_servers` structure (all credentials replaced with placeholders) |
| [`DEMO-RUNBOOK.md`](DEMO-RUNBOOK.md) | The operator runbook used to drive the live shoot |
| [`rbacctl.sh`](rbacctl.sh) | One-command control (`on` / `off` / `status` / `preview` / `logs`), reads connection details from a local `.env` |
| [`.env.example`](.env.example) | Template for the (gitignored) `.env` |
| `hermes-default-architecture.*` | Architecture diagram of the default Hermes setup |

## Security note

This repo is intentionally **sanitized**. The real deployment's config holds OAuth
tokens, a Telegram bot token, and API keys; none of that is here. `.env` (which holds
the VPS address and password) is gitignored and must never be committed. The demo VPS
is a throwaway box.
