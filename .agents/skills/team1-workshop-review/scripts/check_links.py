#!/usr/bin/env python3
"""check_links.py <file-or-dir>... - extract and probe every link in the given files.

Output: one line per unique link: "<verdict> <http_code> <url> [note]"
Verdicts: OK, OK-API (403/405, alive), MOVED? (redirected to another page), DEAD, DEAD? (proxy could not reach the host), PARKED?,
CHECK (unclear, verify by hand), LOCAL (not probed),
INTERNAL (verify in repo), SKIP.

The links come from an untrusted PR and the verdicts end up in a public comment, so local and
private addresses are never contacted. Every hop (redirects included) is parsed with urllib; the
host must be a real name (two or more labels, alphabetic TLD) or a public IP literal.
- Direct mode (no proxy in the env): the name must resolve to global unicast IPs only, and curl is
  pinned to the checked IP with --connect-to (no DNS rebinding).
- Proxy mode (Claude Code cloud sessions): every request goes through the proxy, for every scheme,
  with NO_PROXY ignored. Names that resolve locally must still be public; the rest the proxy resolves.
Run with `python3 -I`.
"""
import ipaddress
import os
import pathlib
import re
import socket
import subprocess
import sys
from urllib.parse import urljoin, urlsplit

LINK = re.compile(r"""\]\(([^)\s]+)\)|https?://[^\s)"'`<>\\\]]+""")
MAX_HOPS = 4
# Claude Code cloud sessions reach the internet only through an HTTPS proxy, and their local DNS
# resolves allowed hosts only. There the proxy decides where connections may go, so we use it and
# skip pinning; a name that does resolve locally must still be public.
# The env is set by the session, not by the PR. Every request (http too, NO_PROXY ignored) then goes
# through this proxy explicitly, so nothing connects directly without the DNS check and pinning.
# ponytail: a hostile domain that resolves to a private IP only at the proxy is the proxy's to block.
PROXY = next((os.environ[k] for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")
              if os.environ.get(k)), None)
TLD = re.compile(r"[a-z]{2,63}|xn--[a-z0-9-]{2,59}")
IP_IN_NAME = re.compile(r"(^|[.-])(\d{1,3}[.-]){3}\d{1,3}([.-]|$)|(^|\.)(nip\.io|sslip\.io|xip\.io|localtest\.me|lvh\.me)$")


def links(paths):
    found = set()
    for arg in paths:
        p = pathlib.Path(arg)
        for f in [p] if p.is_file() else (x for x in p.rglob("*") if x.is_file()):
            text = f.read_text(errors="ignore")
            for m in LINK.finditer(text):
                found.add((m.group(1) or m.group(0)).rstrip(".,;:"))
    return sorted(found)


HOSTNAME = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)*$")
IPV6_OK = ipaddress.ip_network("2000::/3")
IPV6_EMBEDS_V4 = [ipaddress.ip_network(n) for n in ("2002::/16", "2001::/32", "64:ff9b::/96", "64:ff9b:1::/48")]


def is_public(ip):
    """Global unicast only. IPv6 must be in 2000::/3 and not a 6to4/Teredo/NAT64 wrapper of IPv4."""
    if ip.version == 6:
        if ip not in IPV6_OK or any(ip in n for n in IPV6_EMBEDS_V4):
            return False
    return ip.is_global and not ip.is_multicast


def public_ip(host, port):
    """The first address of host if ALL its addresses are public, else None."""
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise LookupError(host)
    ips = [ipaddress.ip_address(info[4][0].split("%")[0]) for info in infos]
    return ips[0] if ips and all(is_public(ip) for ip in ips) else None


def fetch(url, ip, port):
    """One request, no redirects followed by curl. Returns (code, proxy_connect_code, redirect_url, body_bytes).
    ip given (direct mode): --connect-to sends every connection to that checked IP, whatever host curl
    parses from the URL. ip None (proxy mode): the request goes through PROXY, nothing else."""
    cmd = ["curl", "-s", "--proto", "=http,https", "--max-time", "12", "--max-filesize", "1000000",
           "-o", "-", "-w", "\n%{http_code} %{http_connect} %{remote_ip} %{redirect_url}", url]
    if ip is not None:  # direct network: connect only to the checked IP
        cmd[1:1] = ["--noproxy", "*", "--connect-to", f"::{f'[{ip}]' if ip.version == 6 else ip}:{port}"]
    else:  # proxy mode: always through the proxy, for every scheme and host
        cmd[1:1] = ["--proxy", PROXY, "--noproxy", ""]
    proc = subprocess.run(cmd, capture_output=True, timeout=20)
    body, _, meta = proc.stdout.rpartition(b"\n")
    code, connect, remote, redirect = (meta.decode(errors="ignore").split(" ", 3) + ["", "", ""])[:4]
    if ip is not None and remote and ipaddress.ip_address(remote) != ip:
        return "LOCAL", connect, "", 0
    size = 10**9 if proc.returncode == 63 else len(body)  # 63: bigger than --max-filesize, so a real file
    return code or "000", connect, redirect.strip(), size


def last_segment(u):
    return urlsplit(u).path.rstrip("/").rsplit("/", 1)[-1].lower().removesuffix(".git")


def moved_to(orig, final):
    """The final URL if a redirect took a deep link to a different page (a parent, the home page or
    another tool), else None. go.team1.network short links always redirect elsewhere: they're fine."""
    o = urlsplit(orig)
    if (final == orig or o.hostname == "go.team1.network" or o.path.strip("/") == ""
            or urlsplit(final).hostname == "raw.githubusercontent.com"):  # install scripts (getfoundry.sh/install)
        return None
    f = urlsplit(final)
    deeper = f.hostname == o.hostname and f.path.startswith(o.path.rstrip("/") + "/")  # /x -> /x/welcome
    return None if deeper or last_segment(orig) == last_segment(final) else final


def probe(url):
    orig = url
    note = ""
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
        if not HOSTNAME.match(host):
            try:
                ipaddress.ip_address(host)
            except ValueError:
                return f"CHECK -   {orig}  (not probed: unusual hostname)"
        try:
            port = parts.port or (443 if parts.scheme == "https" else 80)
        except ValueError:
            return f"CHECK -   {orig}  (bad port)"
        try:
            literal = ipaddress.ip_address(host)
        except ValueError:
            literal = None
        labels = host.split(".")
        if (literal is not None and not is_public(literal)
                # a real name: 2+ labels and an alphabetic TLD. Rejects vm, metadata, 2130706433,
                # 0x7f000001, 127.0.0.0x1 and other IPs in disguise.
                or literal is None and (len(labels) < 2 or not TLD.fullmatch(labels[-1]))
                or labels[-1] in ("localhost", "local", "internal", "lan", "home", "corp")):
            return f"LOCAL -   {orig}  (not probed: local or private address)"
        if literal is None and IP_IN_NAME.search(host):  # 127.0.0.1.nip.io, ec2-3-4-5-6...: can't tell public from private
            return f"LOCAL -   {orig}  (not probed: IP address in the host name)"
        if PROXY and parts.scheme == "http":
            # The cloud proxy only tunnels HTTPS (plain http gets its own 405), so probe the https form.
            if parts.port:
                return f"CHECK -   {orig}  (http:// with a port can't be probed through the proxy - verify by hand)"
            url = "https" + url[4:]
            port = 443
            note = "  (probed as https://; the http:// form itself is unverified)"
        if PROXY and host in ("github.com", "www.github.com", "api.github.com"):
            # In cloud sessions the session's own GitHub proxy answers github.com inside the tunnel:
            # 403 for any repo outside the session, existing or not. raw.githubusercontent.com gives real 404s.
            seg = [p for p in parts.path.split("/") if p]
            if host != "api.github.com" and len(seg) >= 5 and seg[2] == "blob":
                url = "https://raw.githubusercontent.com/" + "/".join(seg[:2] + seg[3:])
                note = f"{note}  (checked as raw.githubusercontent.com)"
            elif host != "api.github.com" and len(seg) == 2:
                repo = seg[1].removesuffix(".git")
                url = f"https://raw.githubusercontent.com/{seg[0]}/{repo}/HEAD/README.md"
                note = f"{note}  (checked via the repo's README.md; a 404 can also mean no README)"
            else:
                return f"CHECK -   {orig}  (github.com is answered by the session's GitHub proxy - verify by hand){note}"
            host, port = "raw.githubusercontent.com", 443
        ip = None
        try:
            ip = public_ip(host, port)  # also behind a proxy: a name that resolves locally must be public
            if ip is None:
                return f"LOCAL -   {orig}  (not probed: local or private address)"
        except LookupError:
            if not PROXY:  # behind a proxy local DNS can't be trusted (it resolves allowed hosts only): the proxy resolves the name
                return f"DEAD 000 {orig}  (DNS: no such host - confirm, then find a replacement)"
        code, connect, redirect, size = fetch(url, None if PROXY else ip, port)
        if code == "LOCAL":
            return f"LOCAL -   {orig}  (not probed: connected to an unexpected address)"
        if PROXY and connect != "200":  # the status is only the origin's if the tunnel opened
            if connect in ("502", "503", "504"):
                return f"DEAD? 000 {orig}  (proxy could not reach the host, CONNECT {connect} - confirm, then find a replacement){note}"
            return f"CHECK 000 {orig}  (no tunnel through the proxy, CONNECT {connect or '-'}: blocked by the network policy or no such host - verify by hand){note}"
        if code.startswith("3") and redirect:
            if "/lander" in redirect:
                return f"PARKED? {code} {orig}  (redirects to a lander page){note}"
            url = urljoin(url, redirect)
            continue
        if code.startswith("2"):
            moved = moved_to(orig, url)
            if moved:
                return f"MOVED? {code} {orig}  (redirects to {moved} - check it is still the page you mean){note}"
            if size < 300:
                return f"PARKED? {code} {orig}  (body {size}B - check for registrar lander){note}"
            return f"OK {code} {orig}{note}"
        if code in ("403", "405"):
            return f"OK-API {code} {orig}  (bot-protected or POST-only endpoint - alive){note}"
        return f"CHECK {code} {orig}{note}"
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
        elif re.match(r"[a-z][a-z0-9+.-]*:", u, re.I):  # mailto:, tel:, ...
            print(f"SKIP -   {u}")
        else:
            print(f"INTERNAL -   {u}  (relative link or #anchor: verify it resolves in the repo)")


if __name__ == "__main__":
    main()
