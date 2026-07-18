# ─────────────────────────────────────────────────────────────────────────────
# EXCERPT of Hermes  gateway/run.py  — RBAC-relevant regions only.
#
# The full file is a third-party framework (~17,000 lines) and is NOT
# redistributed here. This excerpt shows only the three regions the RBAC patch
# touches, so the change can be reviewed as a normal diff. Original line numbers
# are noted in each region header.
#
# See the accompanying PR for the exact change (rbac-patch.diff has the raw
# unified diff taken from the running box).
# ─────────────────────────────────────────────────────────────────────────────


# ── region 1: main gateway flow — around line 10614 ──────────────────────────
def _build_agent_main_flow(user_config, platform_key, source):

    from hermes_cli.tools_config import _get_platform_tools
    enabled_toolsets = sorted(_get_platform_tools(user_config, platform_key))
    agent_cfg = user_config.get("agent") or {}
    disabled_toolsets = agent_cfg.get("disabled_toolsets") or None
    # ... agent is built from enabled_toolsets below ...


# ── region 2: background-task flow — around line 14567 ───────────────────────
def _build_agent_background_task(user_config, platform_key, source):

    from hermes_cli.tools_config import _get_platform_tools
    enabled_toolsets = sorted(_get_platform_tools(user_config, platform_key))
    agent_cfg_local = user_config.get("agent") or {}
    disabled_toolsets = agent_cfg_local.get("disabled_toolsets") or None
    # ... agent is built from enabled_toolsets below ...


# ── region 3: end of file — around line 17071 ────────────────────────────────
if __name__ == "__main__":
    main()
