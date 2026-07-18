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
    enabled_toolsets = _rbac_filter_toolsets(enabled_toolsets, source, user_config)
    agent_cfg = user_config.get("agent") or {}
    disabled_toolsets = agent_cfg.get("disabled_toolsets") or None
    # ... agent is built from enabled_toolsets below ...


# ── region 2: background-task flow — around line 14567 ───────────────────────
def _build_agent_background_task(user_config, platform_key, source):

    from hermes_cli.tools_config import _get_platform_tools
    enabled_toolsets = sorted(_get_platform_tools(user_config, platform_key))
    enabled_toolsets = _rbac_filter_toolsets(enabled_toolsets, source, user_config)
    agent_cfg_local = user_config.get("agent") or {}
    disabled_toolsets = agent_cfg_local.get("disabled_toolsets") or None
    # ... agent is built from enabled_toolsets below ...


# ── region 3: end of file — around line 17071 ────────────────────────────────
if __name__ == "__main__":
    main()


def _rbac_filter_toolsets(enabled_toolsets, source, user_config):
    """Per-user RBAC keyed to source.user_id (gateway.user_roles). FAIL CLOSED."""
    import fnmatch, logging
    log = logging.getLogger("hermes.rbac")
    try:
        roles = ((user_config.get("gateway") or {}).get("user_roles")) or {}
        if not roles:
            return list(enabled_toolsets)  # feature unconfigured: no-op
        uid = str(getattr(source, "user_id", "") or "")
        role = roles.get(uid) or roles.get("default")
        if role is None:
            log.warning("[RBAC] user=%s: no role, no default -> DENY ALL", uid)
            return []
        ts = list(enabled_toolsets)
        allowed = role.get("allowed_tools")
        blocked = role.get("blocked_tools")
        if allowed is not None and allowed not in ("all", ["all"], ["*"]):
            pats = [allowed] if isinstance(allowed, str) else list(allowed)
            ts = [t for t in ts if any(fnmatch.fnmatch(t, p) for p in pats)]
        elif blocked is not None:
            pats = [blocked] if isinstance(blocked, str) else list(blocked)
            ts = [t for t in ts if not any(fnmatch.fnmatch(t, p) for p in pats)]
        ts = sorted(ts)
        log.info("[RBAC] user=%s role=%s in=%d out=%d toolsets=%s",
                 uid, role.get("role", "?"), len(list(enabled_toolsets)), len(ts), ts)
        return ts
    except Exception as e:
        log.error("[RBAC] filter failed (%s) -> DENY ALL", e)
        return []
