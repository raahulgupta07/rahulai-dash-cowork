"""Universal skill import — fetch a Claude-style skill from ANY source and
stage it as a local temp folder the existing importer can consume.

A staged skill folder always has ``SKILL.md`` at its root plus any bundled
files (``scripts/*.py``, ``references/*``, …) preserving their relative
paths. :func:`stage_skill_source` returns that folder's path; the CALLER owns
cleanup (``shutil.rmtree``). :func:`compat_check` scans a staged folder and
reports whether it can run in our runtime image.

Sources supported (``source_type``):
  * ``github``  — a GitHub repo/blob/tree URL (+ optional in-repo ``skill_path``)
  * ``url``     — a raw ``SKILL.md`` URL, or a ``.zip`` / ``.tar.gz`` URL
  * ``archive`` — a base64 ``.zip`` / ``.tar.gz`` upload

SECURITY: every outbound HTTP GET is SSRF-guarded (private / loopback /
link-local / metadata IPs refused, http(s) only, redirects re-validated),
size-capped, and archives are extracted with zip-slip / symlink / absolute-path
protection. No shell-out, no ``git clone``.

Self-contained: depends only on ``httpx`` (already a dependency) + stdlib, and
reuses the repo's existing SSRF host check when present.
"""

from __future__ import annotations

import ast
import base64
import io
import ipaddress
import logging
import os
import posixpath
import re
import shutil
import socket
import sys
import tarfile
import tempfile
import zipfile
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote, urljoin, urlparse

import httpx

logger = logging.getLogger(__name__)

__all__ = [
    "SkillImportError",
    "stage_skill_source",
    "stage_all_skills_in_repo",
    "compat_check",
    "IMAGE_LIBS",
]


# --------------------------------------------------------------------------- #
# Limits
# --------------------------------------------------------------------------- #
MAX_FILES = 60          # real skills (docx/pptx) bundle assets+refs+scripts; 8MB total is the real guard
MAX_FILE_BYTES = 2 * 1024 * 1024          # 2 MB per file
MAX_TOTAL_BYTES = 8 * 1024 * 1024         # 8 MB across the whole skill
MAX_REDIRECTS = 5
HTTP_TIMEOUT = 15.0
_SKILL_MD = "SKILL.md"
MAX_BULK_SKILLS = 40    # hard ceiling for a single bulk-import walk
_BULK_MAX_DEPTH = 4     # directory levels to descend
_BULK_MAX_DIR_VISITS = 200  # total _gh_list calls (guard huge repos)


class SkillImportError(Exception):
    """Raised on any staging failure (bad url, no SKILL.md, too big, blocked host)."""


# --------------------------------------------------------------------------- #
# Third-party libs present in our runtime image (import names, NOT pip names).
# stdlib modules are always available and are never flagged as missing.
# --------------------------------------------------------------------------- #
IMAGE_LIBS: frozenset = frozenset(
    {
        "openpyxl",
        "pandas",
        "lxml",
        "pptx",
        "docx",
        "reportlab",
        "pypdf",
        "fitz",
        "PIL",
        "numpy",
        "matplotlib",
        "duckdb",
        "sqlglot",
        "httpx",
        "requests",
        "bs4",
        "pdfplumber",
        "tabulate",
        "markitdown",
    }
)

# Markers that a script reaches out to a paid / external API.
_EXTERNAL_API_MARKERS = (
    "minimax",
    "minimax_api",
    "api_key",
    "apikey",
    "openai.",
    "anthropic.",
    "elevenlabs",
    "replicate",
    "bearer ",
)

# Non-Python runtime files that mean the skill won't run in our Python sandbox.
_NON_PYTHON_RUNTIME_EXTS = (".cs", ".csproj", ".ts", ".tsx", ".js", ".mjs", ".go", ".rs", ".java")


# --------------------------------------------------------------------------- #
# SSRF guard — reuse the repo's helper if importable, else a local equivalent.
# --------------------------------------------------------------------------- #
try:  # pragma: no cover - import shape depends on runtime
    from app.ai.http.safe_client import is_safe_host as _is_safe_host  # type: ignore
except Exception:  # pragma: no cover
    _is_safe_host = None


def _local_is_safe_host(hostname: Optional[str]) -> bool:
    """Resolve ``hostname`` and return True iff EVERY resolved IP is public."""
    if not hostname:
        return False
    lowered = hostname.lower()
    if lowered == "localhost" or lowered.endswith(".localhost"):
        return False
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    saw = False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return False
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            return False
        saw = True
    return saw


def _assert_public_url(url: str) -> None:
    """Refuse anything that isn't a public http(s) URL (SSRF guard)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise SkillImportError(f"Only http(s) URLs are allowed, got: {parsed.scheme or 'none'}")
    host = parsed.hostname
    if not host:
        raise SkillImportError("URL has no host.")
    check = _is_safe_host or _local_is_safe_host
    if not check(host):
        raise SkillImportError(f"Refusing to fetch a non-public / blocked host: {host}")


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
async def _get_bytes(
    url: str,
    *,
    github_token: Optional[str] = None,
    accept: Optional[str] = None,
    max_bytes: int = MAX_FILE_BYTES,
) -> Tuple[bytes, str]:
    """GET ``url`` → (body, content_type). SSRF-guarded, size-capped, redirects
    followed manually and re-validated at every hop. Raises SkillImportError."""
    headers: Dict[str, str] = {"User-Agent": "CityAgent-SkillImport/1.0"}
    if accept:
        headers["Accept"] = accept
    if github_token:
        headers["Authorization"] = f"token {github_token}"

    current = url
    try:
        async with httpx.AsyncClient(follow_redirects=False, timeout=HTTP_TIMEOUT) as client:
            for _hop in range(MAX_REDIRECTS + 1):
                _assert_public_url(current)
                async with client.stream("GET", current, headers=headers) as resp:
                    if resp.is_redirect:
                        location = resp.headers.get("location")
                        if not location:
                            raise SkillImportError("Redirect without a Location header.")
                        current = urljoin(current, location)
                        continue
                    if resp.status_code == 404:
                        raise SkillImportError(f"Not found (404): {current}")
                    if resp.status_code >= 400:
                        raise SkillImportError(
                            f"HTTP {resp.status_code} fetching {current}"
                        )
                    content_type = (resp.headers.get("content-type") or "").lower()
                    chunks: List[bytes] = []
                    total = 0
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > max_bytes:
                            raise SkillImportError(
                                f"Download exceeds {max_bytes} bytes: {current}"
                            )
                        chunks.append(chunk)
                    return b"".join(chunks), content_type
        raise SkillImportError(f"Too many redirects fetching {url}")
    except httpx.HTTPError as exc:
        raise SkillImportError(f"Request failed for {url}: {exc}") from exc


# --------------------------------------------------------------------------- #
# Staging helpers
# --------------------------------------------------------------------------- #
def _new_tempdir() -> str:
    return tempfile.mkdtemp(prefix="skillimport_")


def _safe_rel(name: str) -> Optional[str]:
    """Normalise an archive/member path to a safe relative path, or None if it
    escapes the extraction root (zip-slip), is absolute, or is empty."""
    if not name:
        return None
    name = name.replace("\\", "/")
    if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
        return None  # absolute (posix or windows drive)
    norm = posixpath.normpath(name)
    if norm in (".", "") or norm.startswith("../") or "/../" in norm or norm == "..":
        return None
    return norm


def _write_file(dest_root: str, rel_path: str, data: bytes, counters: Dict[str, int]) -> None:
    """Write ``data`` to ``dest_root/rel_path`` enforcing file-count and size caps."""
    if len(data) > MAX_FILE_BYTES:
        raise SkillImportError(f"File exceeds {MAX_FILE_BYTES} bytes: {rel_path}")
    counters["files"] += 1
    counters["bytes"] += len(data)
    if counters["files"] > MAX_FILES:
        raise SkillImportError(f"Skill has more than {MAX_FILES} files.")
    if counters["bytes"] > MAX_TOTAL_BYTES:
        raise SkillImportError(f"Skill exceeds {MAX_TOTAL_BYTES} total bytes.")
    target = os.path.join(dest_root, rel_path)
    os.makedirs(os.path.dirname(target) or dest_root, exist_ok=True)
    with open(target, "wb") as fh:
        fh.write(data)


def _find_skill_md_root(root: str) -> Optional[str]:
    """Return the directory that should be treated as the skill root.

    Prefers ``SKILL.md`` at ``root``; else, if exactly one top-level directory
    contains a ``SKILL.md`` at ITS root, returns that directory; else None.
    """
    if os.path.isfile(os.path.join(root, _SKILL_MD)):
        return root
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return None
    subdirs = [d for d in entries if os.path.isdir(os.path.join(root, d))]
    candidates = [
        os.path.join(root, d)
        for d in subdirs
        if os.path.isfile(os.path.join(root, d, _SKILL_MD))
    ]
    if len(candidates) == 1:
        return candidates[0]
    return None


# --------------------------------------------------------------------------- #
# Archive adapter
# --------------------------------------------------------------------------- #
def _detect_archive_kind(data: bytes) -> Optional[str]:
    """Return 'zip' | 'tar' (any tar incl gz/bz2) or None."""
    if data[:2] == b"PK":
        return "zip"
    if data[:2] == b"\x1f\x8b":  # gzip
        return "tar"
    if data[:3] == b"BZh":  # bzip2
        return "tar"
    # Uncompressed tar carries "ustar" at offset 257.
    if len(data) > 262 and data[257:262] == b"ustar":
        return "tar"
    return None


def _stage_archive_bytes(data: bytes) -> str:
    """Extract archive bytes into a fresh temp dir (safely), re-root onto the
    folder that holds SKILL.md, and return that dir. Raises SkillImportError."""
    kind = _detect_archive_kind(data)
    if kind is None:
        raise SkillImportError("Upload is not a recognised .zip or .tar.gz archive.")

    work = _new_tempdir()
    counters: Dict[str, int] = {"files": 0, "bytes": 0}
    try:
        if kind == "zip":
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    rel = _safe_rel(info.filename)
                    if rel is None:
                        raise SkillImportError(f"Unsafe path in archive: {info.filename}")
                    with zf.open(info) as member:
                        _write_file(work, rel, member.read(), counters)
        else:  # tar
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
                for member in tf.getmembers():
                    if member.isdir():
                        continue
                    if member.issym() or member.islnk() or not member.isfile():
                        raise SkillImportError(
                            f"Refusing archive member (symlink/device): {member.name}"
                        )
                    rel = _safe_rel(member.name)
                    if rel is None:
                        raise SkillImportError(f"Unsafe path in archive: {member.name}")
                    extracted = tf.extractfile(member)
                    if extracted is None:
                        continue
                    _write_file(work, rel, extracted.read(), counters)

        skill_root = _find_skill_md_root(work)
        if skill_root is None:
            raise SkillImportError("No SKILL.md found at the archive root or in a single top folder.")
        if skill_root == work:
            return work
        # Re-root: move the containing folder to a clean dest so SKILL.md sits at root.
        dest = _new_tempdir()
        for entry in os.listdir(skill_root):
            shutil.move(os.path.join(skill_root, entry), os.path.join(dest, entry))
        shutil.rmtree(work, ignore_errors=True)
        return dest
    except (zipfile.BadZipFile, tarfile.TarError) as exc:
        shutil.rmtree(work, ignore_errors=True)
        raise SkillImportError(f"Corrupt archive: {exc}") from exc
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise


# --------------------------------------------------------------------------- #
# GitHub adapter
# --------------------------------------------------------------------------- #
def _parse_github_url(repo_url: str) -> Tuple[str, str, Optional[str], str]:
    """Parse a GitHub URL → (owner, repo, ref_or_None, in_repo_path).

    Handles ``/OWNER/REPO``, ``/OWNER/REPO/blob/REF/path...`` and
    ``/OWNER/REPO/tree/REF/path...``. ``ref`` is None for a bare repo root.
    """
    parsed = urlparse(repo_url)
    if "github.com" not in (parsed.netloc or "").lower():
        raise SkillImportError("repo_url must be a github.com URL.")
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise SkillImportError("repo_url must include OWNER/REPO.")
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    ref: Optional[str] = None
    path = ""
    if len(parts) >= 4 and parts[2] in ("blob", "tree"):
        ref = parts[3]
        path = "/".join(parts[4:])
    path = unquote(path).strip("/")
    return owner, repo, ref, path


async def _gh_list(
    owner: str, repo: str, path: str, ref: str, token: Optional[str]
) -> Optional[list]:
    """List a repo path via the Contents API. Returns parsed JSON (list for a
    dir, single-item list for a file) or None on 404."""
    import json

    api = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}?ref={ref}"
    try:
        body, _ = await _get_bytes(
            api,
            github_token=token,
            accept="application/vnd.github+json",
            max_bytes=MAX_FILE_BYTES,
        )
    except SkillImportError as exc:
        if "404" in str(exc):
            return None
        raise
    data = json.loads(body.decode("utf-8", errors="replace"))
    return data if isinstance(data, list) else [data]


async def _gh_tree(
    owner: str, repo: str, ref: str, token: Optional[str]
) -> Optional[Tuple[list, bool]]:
    """Fetch the WHOLE repo tree in ONE call via the Git Trees API (recursive).
    Returns ``(entries, truncated)`` — each entry has ``path`` and ``type``
    ('blob'|'tree') — or None on 404. Used for bulk discovery so a repo with N
    skills costs 1 API call instead of one Contents call per directory (which
    quickly exhausts GitHub's 60/hr unauthenticated limit)."""
    import json

    api = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{ref}?recursive=1"
    try:
        body, _ = await _get_bytes(
            api,
            github_token=token,
            accept="application/vnd.github+json",
            max_bytes=MAX_TOTAL_BYTES,
        )
    except SkillImportError as exc:
        if "404" in str(exc):
            return None
        raise
    data = json.loads(body.decode("utf-8", errors="replace"))
    tree = data.get("tree") if isinstance(data, dict) else None
    if not isinstance(tree, list):
        return None
    return tree, bool(data.get("truncated"))


async def _gh_download_dir(
    owner: str,
    repo: str,
    path: str,
    ref: str,
    token: Optional[str],
    dest_root: str,
    rel_prefix: str,
    counters: Dict[str, int],
) -> None:
    """Recursively download a repo folder into ``dest_root`` under ``rel_prefix``."""
    listing = await _gh_list(owner, repo, path, ref, token)
    if listing is None:
        raise SkillImportError(f"GitHub path not found: {path or '/'} @ {ref}")
    for entry in listing:
        etype = entry.get("type")
        name = entry.get("name")
        if not name:
            continue
        rel = posixpath.join(rel_prefix, name) if rel_prefix else name
        if etype == "dir":
            await _gh_download_dir(
                owner, repo, entry.get("path", ""), ref, token, dest_root, rel, counters
            )
        elif etype == "file":
            download_url = entry.get("download_url")
            if not download_url:
                continue
            data, _ = await _get_bytes(download_url, github_token=token, max_bytes=MAX_FILE_BYTES)
            _write_file(dest_root, rel, data, counters)


async def _stage_github(
    repo_url: Optional[str],
    skill_path: Optional[str],
    token: Optional[str],
) -> str:
    if not repo_url:
        raise SkillImportError("github source requires repo_url.")
    owner, repo, ref, url_path = _parse_github_url(repo_url)

    # Explicit skill_path overrides the path parsed from the URL.
    folder = (skill_path or url_path or "").strip("/")
    # If the path points AT SKILL.md, the folder is its parent.
    if folder.lower().endswith("/" + _SKILL_MD.lower()) or folder == _SKILL_MD:
        folder = posixpath.dirname(folder)

    refs_to_try = [ref] if ref else ["main", "master"]

    last_err: Optional[SkillImportError] = None
    for candidate_ref in refs_to_try:
        dest = _new_tempdir()
        counters: Dict[str, int] = {"files": 0, "bytes": 0}
        try:
            await _gh_download_dir(
                owner, repo, folder, candidate_ref, token, dest, "", counters
            )
            if not os.path.isfile(os.path.join(dest, _SKILL_MD)):
                # Maybe the folder itself is one level up; try single-subfolder re-root.
                rerooted = _find_skill_md_root(dest)
                if rerooted and rerooted != dest:
                    final = _new_tempdir()
                    for entry in os.listdir(rerooted):
                        shutil.move(os.path.join(rerooted, entry), os.path.join(final, entry))
                    shutil.rmtree(dest, ignore_errors=True)
                    return final
                raise SkillImportError(
                    f"No {_SKILL_MD} at repo path '{folder or '/'}' (ref {candidate_ref})."
                )
            return dest
        except SkillImportError as exc:
            shutil.rmtree(dest, ignore_errors=True)
            last_err = exc
            # Only fall through to the next ref for a not-found style failure.
            if ref is not None or ("not found" not in str(exc).lower() and "404" not in str(exc)):
                raise
    raise last_err or SkillImportError("Failed to stage GitHub skill.")


# --------------------------------------------------------------------------- #
# Public: stage_all_skills_in_repo (marketplace bulk import)
# --------------------------------------------------------------------------- #
async def stage_all_skills_in_repo(
    *,
    repo_url: str,
    github_token: Optional[str] = None,
    max_skills: int = 30,
) -> Tuple[List[dict], int]:
    """Discover EVERY skill in a GitHub repo and stage each one locally.

    Walks the repo tree (bounded BFS) from the URL's in-repo path (or root),
    collecting every directory that DIRECTLY contains a ``SKILL.md``, then
    stages each via :func:`stage_skill_source`.

    Returns ``(results, found_count)`` where ``found_count`` is the number of
    skill folders discovered (before capping to ``max_skills``) and each entry
    in ``results`` is either:
      * ``{"path": <in-repo path>, "dir": <tempdir>}``   — staged OK; the CALLER
        must ``shutil.rmtree`` the dir, OR
      * ``{"path": <in-repo path>, "error": <str>}``     — this folder failed.

    Never raises for a single bad folder. Raises :class:`SkillImportError` only
    when the repo itself is unreachable or has no ``SKILL.md`` anywhere.
    """
    owner, repo, ref, url_path = _parse_github_url(repo_url)
    start_path = (url_path or "").strip("/")

    # --- Discovery: ONE recursive Git-Trees call (cheap on rate limit), which
    # also resolves the ref. Fall back to a bounded Contents BFS only if the
    # tree is unavailable or truncated (very large repos). ---
    _skill_lower = _SKILL_MD.lower()
    refs_to_try = [ref] if ref else ["main", "master"]
    resolved_ref: Optional[str] = None
    tree: Optional[list] = None
    truncated = False
    for candidate in refs_to_try:
        got = await _gh_tree(owner, repo, candidate, github_token)
        if got is not None:
            resolved_ref, (tree, truncated) = candidate, got
            break
    if resolved_ref is None:
        raise SkillImportError(f"Repo unreachable or empty: {repo_url}")

    skill_paths: List[str] = []
    if tree is not None and not truncated:
        # A blob named SKILL.md marks its parent directory as a skill.
        prefix = (start_path + "/") if start_path else ""
        for e in tree:
            if e.get("type") != "blob":
                continue
            p = (e.get("path") or "")
            base = p.rsplit("/", 1)[-1]
            if base.lower() != _skill_lower:
                continue
            if start_path and not (p == prefix + _SKILL_MD or p.startswith(prefix)):
                continue
            parent = p.rsplit("/", 1)[0] if "/" in p else ""
            skill_paths.append(parent)
    else:
        # Fallback: bounded BFS over directories; a dir with SKILL.md is a leaf.
        seen_dirs: set = set()
        visits = 0
        queue: List[Tuple[str, int]] = [(start_path, 0)]
        while queue:
            path, depth = queue.pop(0)
            if path in seen_dirs:
                continue
            seen_dirs.add(path)
            if visits >= _BULK_MAX_DIR_VISITS:
                break
            visits += 1
            listing = await _gh_list(owner, repo, path, resolved_ref, github_token)
            if listing is None:
                continue
            files = [e for e in listing if e.get("type") == "file"]
            subdirs = [e for e in listing if e.get("type") == "dir"]
            has_skill_md = any(
                (f.get("name") or "").lower() == _skill_lower for f in files
            )
            if has_skill_md:
                skill_paths.append(path)
                continue
            if depth < _BULK_MAX_DEPTH:
                for d in subdirs:
                    dpath = d.get("path")
                    if dpath and dpath not in seen_dirs:
                        queue.append((dpath, depth + 1))

    # De-dupe while preserving order.
    deduped: List[str] = []
    _seen: set = set()
    for p in skill_paths:
        if p not in _seen:
            _seen.add(p)
            deduped.append(p)

    if not deduped:
        raise SkillImportError(f"No SKILL.md found anywhere in {repo_url}")

    found_count = len(deduped)
    cap = max(1, min(int(max_skills or 0) or MAX_BULK_SKILLS, MAX_BULK_SKILLS))
    to_stage = deduped[:cap]

    results: List[dict] = []
    for path in to_stage:
        try:
            staged_dir = await stage_skill_source(
                source_type="github",
                repo_url=repo_url,
                skill_path=path,
                github_token=github_token,
            )
            results.append({"path": path, "dir": staged_dir})
        except SkillImportError as exc:
            results.append({"path": path, "error": str(exc)})
    return results, found_count


# --------------------------------------------------------------------------- #
# URL adapter
# --------------------------------------------------------------------------- #
def _to_raw_github(url: str) -> str:
    """Convert a github.com/.../blob/... URL to raw.githubusercontent.com."""
    parsed = urlparse(url)
    if "github.com" not in (parsed.netloc or "").lower():
        return url
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 5 and parts[2] == "blob":
        owner, repo, ref = parts[0], parts[1], parts[3]
        rest = "/".join(parts[4:])
        return f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{rest}"
    return url


async def _stage_url(url: Optional[str], token: Optional[str]) -> str:
    if not url:
        raise SkillImportError("url source requires a url.")
    fetch_url = _to_raw_github(url)
    lowered = urlparse(fetch_url).path.lower()
    looks_archive = lowered.endswith(".zip") or lowered.endswith(".tar.gz") or lowered.endswith(".tgz")

    data, content_type = await _get_bytes(
        fetch_url, github_token=token, max_bytes=MAX_TOTAL_BYTES
    )

    ct_archive = any(
        m in content_type
        for m in ("application/zip", "application/x-gzip", "application/gzip", "x-tar", "octet-stream")
    )
    if looks_archive or (ct_archive and _detect_archive_kind(data) is not None):
        return _stage_archive_bytes(data)

    # Otherwise treat the body as a raw SKILL.md.
    if len(data) > MAX_FILE_BYTES:
        raise SkillImportError(f"SKILL.md exceeds {MAX_FILE_BYTES} bytes.")
    dest = _new_tempdir()
    try:
        _write_file(dest, _SKILL_MD, data, {"files": 0, "bytes": 0})
        return dest
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        raise


# --------------------------------------------------------------------------- #
# Public: stage_skill_source
# --------------------------------------------------------------------------- #
async def stage_skill_source(
    *,
    source_type: str,
    repo_url: Optional[str] = None,
    skill_path: Optional[str] = None,
    url: Optional[str] = None,
    archive_b64: Optional[str] = None,
    github_token: Optional[str] = None,
) -> str:
    """Fetch a skill from ``source_type`` and stage it as a local temp folder
    with ``SKILL.md`` at its root (+ bundled files, relative paths preserved).

    Returns the temp dir path. The CALLER must ``shutil.rmtree`` it. Raises
    :class:`SkillImportError` on any failure.
    """
    st = (source_type or "").strip().lower()
    if st == "github":
        return await _stage_github(repo_url, skill_path, github_token)
    if st == "url":
        return await _stage_url(url, github_token)
    if st == "archive":
        if not archive_b64:
            raise SkillImportError("archive source requires archive_b64.")
        try:
            raw = base64.b64decode(archive_b64, validate=False)
        except Exception as exc:
            raise SkillImportError(f"archive_b64 is not valid base64: {exc}") from exc
        if len(raw) > MAX_TOTAL_BYTES:
            raise SkillImportError(f"Archive exceeds {MAX_TOTAL_BYTES} bytes.")
        return _stage_archive_bytes(raw)
    raise SkillImportError(f"Unknown source_type: {source_type!r} (expected github|url|archive).")


# --------------------------------------------------------------------------- #
# Public: compat_check
# --------------------------------------------------------------------------- #
def _stdlib_names() -> frozenset:
    names = getattr(sys, "stdlib_module_names", None)
    if names:
        return frozenset(names)
    # Fallback for very old interpreters (we run 3.12, so this rarely triggers).
    return frozenset(
        {
            "os", "sys", "re", "json", "math", "io", "time", "datetime", "typing",
            "pathlib", "collections", "itertools", "functools", "subprocess", "csv",
            "random", "logging", "base64", "hashlib", "urllib", "http", "socket",
        }
    )


def _top_imports(source: str) -> List[str]:
    """Return the set of top-level module names imported by a python source."""
    mods: set = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue  # relative import — part of the skill itself
            if node.module:
                mods.add(node.module.split(".")[0])
    return sorted(mods)


def _looks_external_api(text: str) -> bool:
    low = text.lower()
    if any(marker in low for marker in _EXTERNAL_API_MARKERS):
        return True
    # requests.post( to a non-localhost host.
    if "requests.post(" in low:
        for m in re.finditer(r"https?://([^\s'\"/)]+)", low):
            host = m.group(1)
            if host not in ("localhost", "127.0.0.1") and not host.startswith("127."):
                return True
    return False


def compat_check(folder: str) -> dict:
    """Scan a staged skill folder → compatibility report.

    ``{"status": "ready"|"needs_lib"|"wont_run", "missing_libs": [...],
       "external_api": bool, "notes": [...]}``. Never raises.
    """
    try:
        stdlib = _stdlib_names()
        missing: set = set()
        external_api = False
        notes: List[str] = []
        py_scripts: List[str] = []
        non_python_runtime: List[str] = []

        for dirpath, _dirs, files in os.walk(folder):
            for fname in files:
                fpath = os.path.join(dirpath, fname)
                rel = os.path.relpath(fpath, folder)
                lower = fname.lower()
                if lower.endswith(".py"):
                    py_scripts.append(fpath)
                elif os.path.splitext(lower)[1] in _NON_PYTHON_RUNTIME_EXTS:
                    non_python_runtime.append(rel)

        for fpath in py_scripts:
            try:
                with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            for mod in _top_imports(text):
                if mod in stdlib or mod in IMAGE_LIBS:
                    continue
                missing.add(mod)
            if _looks_external_api(text):
                external_api = True

        if external_api:
            notes.append("Script references a paid/external API (e.g. api_key / minimax / requests.post to a remote host).")

        # A non-Python primary runnable can't execute in our Python sandbox.
        if non_python_runtime and not py_scripts:
            notes.append(
                "Primary runnable files are not Python "
                f"({', '.join(sorted(set(os.path.splitext(p)[1] for p in non_python_runtime)))}) — won't run here."
            )
            return {
                "status": "wont_run",
                "missing_libs": sorted(missing),
                "external_api": external_api,
                "notes": notes,
            }

        if missing:
            notes.append("Missing libraries not present in the runtime image: " + ", ".join(sorted(missing)))
            return {
                "status": "needs_lib",
                "missing_libs": sorted(missing),
                "external_api": external_api,
                "notes": notes,
            }

        if not py_scripts:
            notes.append("Pure markdown skill (no scripts) — ready.")

        return {
            "status": "ready",
            "missing_libs": [],
            "external_api": external_api,
            "notes": notes,
        }
    except Exception as exc:  # never raise
        logger.warning("compat_check: scan skipped: %s", exc, exc_info=True)
        return {
            "status": "ready",
            "missing_libs": [],
            "external_api": False,
            "notes": ["compat scan skipped"],
        }
