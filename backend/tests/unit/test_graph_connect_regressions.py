"""Regression tests for the Microsoft Graph connector connect path + mailboxes.

Ported from upstream (bagofwords 0.0.468) and adapted to this fork. Covers:

  A. ``ConnectionService._resolve_client_by_type`` must NOT narrow constructor
     kwargs for ``**kwargs`` Graph clients (else the pre-save "Test credentials"
     is built with no auth). This fork already carries that fix.

  B. ``connection_oauth_service.get_oauth_params`` handles ``outlook_mail`` (Bug B,
     upstream d5e9bb0f) so "Sign in with Microsoft" resolves a Graph mail scope.

  C. A file tool addressed by the connection's *name* on a multi-connection agent
     must resolve (not be rejected as "disconnected"). A genuine mismatch reads as
     an invalid SELECTION (upstream 7e7fc62a).

  D. Outlook/Gmail mailboxes advertise MAIL capabilities and surface mail-named
     tools (list_emails/read_email/search_email) INSTEAD of the file tools.

FORK NOTE: the mail tools are behind ``HYBRID_MAIL_TOOLS`` in this fork's registry
(upstream advertises them unconditionally). The catalog-gating test enables that
flag for the process; the module-level fixture makes the whole module MAIL_TOOLS-on.
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.settings import hybrid_flags


@pytest.fixture(autouse=True)
def _mail_tools_on():
    # This fork gates the mailbox tools behind HYBRID_MAIL_TOOLS. Enable it for
    # the process so the registry catalog test sees the mail vocabulary.
    hybrid_flags.set_override("HYBRID_MAIL_TOOLS", True)
    try:
        yield
    finally:
        hybrid_flags.set_override("HYBRID_MAIL_TOOLS", None)


# --------------------------------------------------------------------------- A

# Every registry client whose constructor swallows **kwargs and forwards to a
# parent that actually consumes the credentials.
VAR_KWARGS_GRAPH_TYPES = ["onedrive", "sharepoint", "outlook_mail"]


@pytest.mark.parametrize("ds_type", VAR_KWARGS_GRAPH_TYPES)
def test_resolve_client_by_type_keeps_credentials_for_var_kwargs_clients(ds_type):
    from app.services.connection_service import ConnectionService

    creds = {
        "tenant_id": "11111111-1111-1111-1111-111111111111",
        "client_id": "22222222-2222-2222-2222-222222222222",
        "client_secret": "shhh-secret",
    }
    client = ConnectionService()._resolve_client_by_type(
        data_source_type=ds_type, config={}, credentials=creds
    )
    assert client.tenant_id == creds["tenant_id"]
    assert client.client_id == creds["client_id"]
    assert client.client_secret == creds["client_secret"]


# --------------------------------------------------------------------------- B

ENTRA_OAUTH_TYPES = ["onedrive", "sharepoint", "outlook_mail", "powerbi", "ms_fabric"]


def _fake_connection(conn_type: str):
    conn = MagicMock()
    conn.id = "conn-1"
    conn.type = conn_type
    conn.decrypt_credentials.return_value = {
        "tenant_id": "11111111-1111-1111-1111-111111111111",
        "client_id": "22222222-2222-2222-2222-222222222222",
        "client_secret": "shhh-secret",
    }
    return conn


@pytest.mark.parametrize("conn_type", ENTRA_OAUTH_TYPES)
def test_get_oauth_params_resolves_for_entra_connectors(conn_type):
    from app.services.connection_oauth_service import get_oauth_params

    params = get_oauth_params(_fake_connection(conn_type))
    assert params["provider_name"] == "microsoft"
    assert "login.microsoftonline.com" in params["authorize_url"]
    assert params["scopes"]  # non-empty


def test_outlook_mail_oauth_requests_mail_read_scope():
    from app.services.connection_oauth_service import get_oauth_params

    params = get_oauth_params(_fake_connection("outlook_mail"))
    assert "Mail.Read" in params["scopes"]


def test_outlook_mail_is_obo_provisionable():
    from app.services.connection_oauth_service import (
        ENTRA_OBO_CONNECTION_TYPES,
        _OBO_SCOPES,
    )

    assert "outlook_mail" in ENTRA_OBO_CONNECTION_TYPES
    assert "outlook_mail" in _OBO_SCOPES
    assert "graph.microsoft.com" in _OBO_SCOPES["outlook_mail"]


# --------------------------------------------------------------------------- C

from unittest.mock import AsyncMock, patch  # noqa: E402
import types  # noqa: E402


def _fc_conn(cid, name, typ="sharepoint"):
    c = MagicMock()
    c.id, c.name, c.type, c.is_active = cid, name, typ, True
    return c


def _fc_ds(did, name, conns):
    d = MagicMock()
    d.id, d.name, d.is_active, d.connections = did, name, True, conns
    return d


def _two_sharepoint_agent_ctx():
    ca = _fc_conn("06697b27-20f8-4b69-bac5-386d5c461513", "Employees SharePoint")
    cb = _fc_conn("11111111-1111-1111-1111-111111111111", "Finance SharePoint")
    report = MagicMock()
    report.data_sources = [_fc_ds("aaaa", "Employees", [ca]), _fc_ds("bbbb", "Finance", [cb])]
    return {"db": MagicMock(), "organization": MagicMock(), "report": report, "user": None}, ca


@pytest.mark.asyncio
async def test_resolve_file_client_accepts_connection_name():
    from app.ai.tools.implementations import _file_tool_common as fc
    from app.data_sources.clients.base import Capability

    ctx, ca = _two_sharepoint_agent_ctx()
    fake_client = types.SimpleNamespace(capabilities={Capability.READ_FILE})
    with patch(
        "app.services.connection_service.ConnectionService.construct_client",
        new=AsyncMock(return_value=fake_client),
    ):
        client, err = await fc.resolve_file_client(ctx, "Employees SharePoint", Capability.READ_FILE)
    assert err is None
    assert str(client._bow_connection.id) == str(ca.id)


@pytest.mark.asyncio
async def test_resolve_file_client_bad_selection_is_not_a_disconnection():
    from app.ai.tools.implementations import _file_tool_common as fc
    from app.data_sources.clients.base import Capability

    ctx, _ = _two_sharepoint_agent_ctx()
    client, err = await fc.resolve_file_client(ctx, "Totally Bogus", Capability.READ_FILE)
    assert client is None
    assert "Invalid file-source selection" in err
    assert "NOT a disconnection" in err
    assert "Employees SharePoint" in err and "06697b27-20f8-4b69-bac5-386d5c461513" in err


@pytest.mark.asyncio
async def test_resolve_file_data_source_accepts_names():
    from app.ai.tools.implementations import _file_tool_common as fc

    ctx, ca = _two_sharepoint_agent_ctx()
    ds1, e1 = await fc.resolve_file_data_source(ctx, "Employees SharePoint")  # connection name
    ds2, e2 = await fc.resolve_file_data_source(ctx, "Finance")               # data_source name
    ds3, e3 = await fc.resolve_file_data_source(ctx, "06697b27-20f8-4b69-bac5-386d5c461513")  # id
    assert e1 is None and ds1.name == "Employees"
    assert e2 is None and ds2.name == "Finance"
    assert e3 is None and ds3.name == "Employees"
    _, e4 = await fc.resolve_file_data_source(ctx, "nope")
    assert "Invalid file-source selection" in e4 and "NOT a disconnection" in e4


# --------------------------------------------------------------------------- D


def test_graph_mail_client_advertises_mail_capabilities_only():
    from app.data_sources.clients.graph_mail_client import GraphMailClient
    from app.data_sources.clients.base import Capability

    caps = GraphMailClient.capabilities
    assert caps == {Capability.LIST_EMAILS, Capability.READ_EMAIL, Capability.SEARCH_EMAILS}
    assert Capability.READ_FILE not in caps
    assert Capability.LIST_FILES not in caps
    assert Capability.SEARCH_FILES not in caps


def test_email_tools_registered_with_mail_capability():
    from app.ai.tools.implementations.email_tools import (
        ListEmailsTool, ReadEmailTool, SearchEmailsTool,
    )
    from app.ai.tools.implementations.list_files import ListFilesTool
    from app.ai.tools.implementations.read_file import ReadFileTool
    from app.ai.tools.implementations.search_files import SearchFilesTool
    from app.data_sources.clients.base import Capability

    assert issubclass(ReadEmailTool, ReadFileTool)
    assert issubclass(ListEmailsTool, ListFilesTool)
    assert issubclass(SearchEmailsTool, SearchFilesTool)
    assert ReadEmailTool._required_capability == Capability.READ_EMAIL
    assert ListEmailsTool._required_capability == Capability.LIST_EMAILS
    assert SearchEmailsTool._required_capability == Capability.SEARCH_EMAILS
    assert ReadEmailTool().metadata.name == "read_email"
    assert ReadEmailTool().metadata.requires_capability == "read_email"
    assert ListEmailsTool().metadata.name == "list_emails"
    assert SearchEmailsTool().metadata.name == "search_email"


def test_capability_gating_swaps_file_and_email_vocabularies():
    """A mailbox agent sees only the email tools; a drive agent only the file
    tools; a mixed agent both. In this fork the email tools also require
    HYBRID_MAIL_TOOLS (enabled by the module fixture)."""
    from app.ai.registry import ToolRegistry

    reg = ToolRegistry()

    def catalog(caps):
        names = set()
        for plan in ("research", "action"):
            for c in reg.get_catalog_for_plan_type(plan, available_capabilities=set(caps)):
                names.add(c["name"])
        return names

    mail = catalog({"list_emails", "read_email", "search_emails"})
    drive = catalog({"list_files", "read_file", "search_files"})
    mixed = catalog({"list_emails", "read_email", "search_emails",
                     "list_files", "read_file", "search_files"})

    assert {"list_emails", "read_email", "search_email"} <= mail
    assert not ({"list_files", "read_file", "search_files"} & mail)
    assert {"list_files", "read_file", "search_files"} <= drive
    assert not ({"list_emails", "read_email", "search_email"} & drive)
    assert {"read_email", "read_file"} <= mixed


@pytest.mark.asyncio
async def test_read_email_resolves_mail_client_and_rejects_read_file_verb():
    from app.ai.tools.implementations import _file_tool_common as fc
    from app.data_sources.clients.base import Capability

    mail_conn = _fc_conn("mail-1", "Team Inbox", typ="outlook_mail")
    report = MagicMock()
    report.data_sources = [_fc_ds("dsm", "Team Inbox", [mail_conn])]
    ctx = {"db": MagicMock(), "organization": MagicMock(), "report": report, "user": None}

    mail_client = types.SimpleNamespace(
        capabilities={Capability.LIST_EMAILS, Capability.READ_EMAIL, Capability.SEARCH_EMAILS}
    )
    with patch(
        "app.services.connection_service.ConnectionService.construct_client",
        new=AsyncMock(return_value=mail_client),
    ):
        ok, err = await fc.resolve_file_client(ctx, "Team Inbox", Capability.READ_EMAIL)
        assert err is None and ok is mail_client
        bad, err2 = await fc.resolve_file_client(ctx, "Team Inbox", Capability.READ_FILE)
        assert bad is None and "does not support read_file" in err2
