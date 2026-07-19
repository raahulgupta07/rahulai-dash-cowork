# Fabric Row-Level Security — Design & Build Plan

**Status:** DESIGN / PLAN ONLY — not built, not baked.
**Goal:** the agent can only query the data a given user (via their AD/Entra group) is allowed to see.
**Target:** Microsoft Fabric Lakehouse (SQL endpoint). Power BI team will NOT configure source-side RLS → **enforce inside Dash**, not the source.

Interactive design (Mermaid): `scratchpad/fabric_rls_design.html`.

---

## Decision — enforce in Dash (not source-native)

Two enforcement points, both Dash-side, zero Fabric/PBI configuration:

- **B · Schema scoping** — strip deny tables/columns from grounding so the agent never learns they exist (UX + leak-prevention).
- **D · Query Guard** — THE security boundary. At the execute choke-point `MsFabricClient.execute_query`: parse SQL → block deny-tables → wrap in a subquery injecting the row `WHERE` → mask to allowed columns → resolve `$user.*` tokens.

The agent writes ordinary SQL; the guard rewrites it **below** the agent, before execution → agent and user cannot bypass.

> **Security note:** the guard is only tamper-proof if it rewrites at the execute wrapper using a **real SQL parser (sqlglot)** — never string-concat, and never a prompt rule (bypassable). Works with the shared service-principal `ms_fabric` connector because Dash — not Fabric — enforces.

---

## Policy model

Reuse the **existing** `data_source_memberships.config` JSON column (already reserved *"for future row-level access configuration"*; `PRINCIPAL_TYPE_GROUP="group"` already defined in `app/models/data_source_membership.py`). One row per principal (user OR group):

```jsonc
{
  "default": "deny",                       // unlisted table = no access
  "tables": {
    "Sales": {
      "access": "allow",                   // per-table gate
      "row_filter": { "all": [             // per-row (all=AND, any=OR)
        {"col":"region","op":"in","val":["MMR","YGN"]},
        {"col":"year","op":">=","val":2024}
      ]},
      "columns": ["region","year","net_units"]   // per-column mask (optional)
    },
    "Salary":  { "access": "deny" },        // hidden
    "Members": { "access":"allow",
      "row_filter": { "any": [
        {"col":"owner_upn","op":"=","val":"$user.email"}   // dynamic token
      ]}
    }
  }
}
```

- **Per-table:** `tables.<name>.access` = allow/deny.
- **Per-row:** `row_filter.all` (AND) / `any` (OR); ops `in`/`=`/`>=`/`like`/…
- **Per-column:** `columns` whitelist masks the rest.
- **Dynamic:** `$user.email` / `$user.region` resolved at runtime from AD identity claims → one group policy personalizes per member.

---

## AD / Entra groups — plumbing already exists

An AD group becomes a Dash `Group` row (`app/models/group.py`, `external_id` = group DN/ID) via three existing paths:

| Path | Code | When |
|---|---|---|
| LDAP/AD sync | `app/ee/ldap/sync_service.py:31 sync_groups` (+ job `ee/ldap/jobs.py:34`) | scheduled + manual sync |
| SCIM (Entra/Okta push) | `app/ee/scim/service.py` | IdP pushes group + members |
| OIDC group claim | `dash_config.py:129 group_claim` | on each login |

`group_membership` maps user↔group. **Membership is managed in AD** → syncs to Dash → RLS follows automatically. Admin authors the policy **once per group**, never per person. (Same plumbing `HYBRID_GROUP_ACCESS` uses to share agents to AD groups.)

---

## Who configures — and how

**Who:** org admin (`membership.role='admin'`) OR data-source owner (`owner_user_id`). Reuse the existing `@requires_resource_permission('data_source','manage')` gate (already on `add_data_source_member`, `routes/data_source.py:1424`). No new role. End users / agents never configure — they are enforced against.

**How:** new **"Access & RLS"** tab on the data-source page (rendered only if `can('manage')`):
1. pick principal from the existing members/groups dropdown,
2. per table set allow/deny + add per-row rules (col / op / value or `$user.*`) + optional column whitelist,
3. Save → `PUT /data_sources/{id}/members/{principal}/rls` → validate (cols exist, ops legal) → write `config`.

---

## Runtime (every query, automatic)

```
user logs in (LDAP/OIDC) → group_membership populated
   └─ asks a question
        1. user's group_ids  (GroupMembership → usage_policy_service.py:991 _user_group_ids)
        2. load policies: the user directly + EACH of their groups
        3. MERGE — most-restrictive wins:
             table access: any deny → hidden
             row filters across groups: AND together (security default; OR = optional union)
        4. resolve $user.region / $user.email from AD claims
        5. Query Guard injects merged filter → Fabric runs already-filtered query
```

---

## Build phases (each: backup + approval; branch flow feature/* → dev → staging → main)

| Phase | Work | State |
|---|---|---|
| **P0** | Policy Pydantic schema + validator (user + group principals). Reuse `config` col (~0 migration). | schema new; col exists |
| **P1** | **Query Guard** — sqlglot parse + row-filter inject + deny-table block + col-mask at `MsFabricClient.execute_query` + tests. **Hardest = security boundary.** | new |
| **P2** | Schema scoping — strip deny tables/cols from grounding builder. | new |
| **P3** | Admin UI "Access & RLS" tab (per-table / per-row authoring). | new FE |
| **P4** | Group merge + `$user.*` dynamic tokens (reuse `_user_group_ids`). | mostly reuse |

**Delta over existing = mostly reuse:** group sync ✅, user→group resolver ✅, `membership.config` col ✅, `manage` permission ✅. New = the Guard (P1) + policy schema (P0) + merge rule (P4) + FE tab (P3).

---

## Landmines

- Guard tamper-proof ONLY if injected at the execute wrapper with a real parser (sqlglot). A prompt rule is bypassable.
- Fabric Lakehouse SQL endpoint = read-only T-SQL over Delta → 1-arg `execute_query("SELECT…")` SQL path (NOT the 2-arg DAX path). Connector = `ms_fabric` (service principal) or `ms_fabric_user` (user login).
- Multi-group users: pick AND (intersection) as the security default; OR (union) is an explicit policy choice.
