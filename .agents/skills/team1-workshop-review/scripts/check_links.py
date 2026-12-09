#!/usr/bin/env python3
"""check_links.py <file-or-dir>... - extract and probe every link in the given files.

Output: one line per unique link: "<verdict> <http_code> <url> [note]"
Verdicts: OK, OK-API (403/405, alive), DEAD, PARKED?, CHECK (unclear), LOCAL (not probed),
INTERNAL (verify in repo), SKIP.

The links come from an untrusted PR and the verdicts end up in a public comment, so only public
addresses are ever contacted: every hop (redirects included) is parsed with urllib, must resolve to
global unicast IPs only, and curl is pinned to the checked IP with --resolve (no DNS rebinding).
Run with `python3 -I`.
"""
import ipaddress
import pathlib
import re
import socket
import subprocess
import sys
from urllib.parse import urljoin, urlsplit

LINK = re.compile(r'\]\(([^)\s]+)\)|https?://[^\s)"`<>\\\]]+')
MAX_HOPS = 4


def links(paths):
    found = set()
    for arg in paths:
        p = pathlib.Path(arg)
        for f in [p] if p.is_file() else (x for x in p.rglob("*") if x.is_file()):
            text = f.read_text(errors="ignore")
            for m in LINK.finditer(text):
                found.add((m.group(1) or m.group(0)).rstrip(".,;:"))
    return sorted(found)


def public_ip(host, port):
    """The first address of host if ALL its addresses are global unicast, else None."""
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise LookupError(host)
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast:
            return None
        ips.append(ip)
    return ips[0] if ips else None


def fetch(url, ip, host, port):
    """One request, no redirects followed by curl. Returns (code, redirect_url, body_bytes)."""
    pinned = f"[{ip}]" if ip.version == 6 else str(ip)
    out = subprocess.run(
        ["curl", "-s", "--proto", "=http,https", "--max-time", "12", "--max-filesize", "1000000",
         "--resolve", f"{host}:{port}:{pinned}", "-o", "-", "-w", "\n%{http_code} %{redirect_url}", url],
        capture_output=True, timeout=20,
    ).stdout
    body, _, meta = out.rpartition(b"\n")
    code, _, redirect = meta.decode(errors="ignore").partition(" ")
    return code or "000", redirect.strip(), len(body)


def probe(url):
    orig = url
    for _ in range(MAX_HOPS + 1):
        try:
            parts = urlsplit(url)
        except ValueError:
            return f"CHECK -   {orig}  (not probed: unparseable URL)"
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return f"SKIP -   {orig}"
        if "@" in parts.netloc:
            return f"LOCAL -   {orig}  (not probed: credentials in URL)"
        host = parts.hostname
        try:
            port = parts.port or (443 if parts.scheme == "https" else 80)
        except ValueError:
            return f"CHECK -   {orig}  (bad port)"
        try:
            ip = public_ip(host, port)
        except LookupError:
            return f"DEAD 000 {orig}  (DNS: no such host - confirm, then find a replacement)"
        if ip is None:
            return f"LOCAL -   {orig}  (not probed: local or private address)"
        code, redirect, size = fetch(url, ip, host, port)
        if code.startswith("3") and redirect:
            if "/lander" in redirect:
                return f"PARKED? {code} {orig}  (redirects to a lander page)"
            url = urljoin(url, redirect)
            continue
        if code.startswith("2"):
            if size < 300:
                return f"PARKED? {code} {orig}  (body {size}B - check for registrar lander)"
            return f"OK {code} {orig}"
        if code in ("403", "405"):
            return f"OK-API {code} {orig}  (bot-protected or POST-only endpoint - alive)"
        return f"CHECK {code} {orig}"
    return f"CHECK 3xx {orig}  (more than {MAX_HOPS} redirects)"


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: check_links.py <file-or-dir>...")
    found = links(sys.argv[1:])
    if not found:
        print("no links found")
    for u in found:
        if u.startswith("/"):
            print(f"INTERNAL -   {u}  (verify target exists in repo content)")
        elif re.match(r"https?://", u):
            print(probe(u))
        else:
            print(f"SKIP -   {u}")


if __name__ == "__main__":
    main()
