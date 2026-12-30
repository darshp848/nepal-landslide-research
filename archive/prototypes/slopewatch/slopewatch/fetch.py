"""Optional download with the user's own Earthdata token.

The token is read from EARTHDATA_TOKEN or from the file named in EARTHDATA_TOKEN_FILE. It is sent only over https to hosts of NASA and ASF.
Redirects are followed by hand, so a storage host never sees it. It is never printed, logged or stored, and server texts are not repeated."""
import http.client
import os
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

HOSTS = ("nasa.gov", "asf.alaska.edu")
HDF5 = b"\x89HDF\r\n\x1a\n"


class FetchError(Exception):
    """Plain message, free of the token, of signed addresses and of server texts."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def trusted(url):
    try:
        p = urlsplit(url)
        host, port = (p.hostname or "").lower(), p.port
    except ValueError:  # its text would repeat the address
        return False
    return p.scheme == "https" and port in (None, 443) and p.username is None and any(host == h or host.endswith("." + h) for h in HOSTS)


def _join(base, where):
    try:
        q = urljoin(base, where)
        p = urlsplit(q)
        p.port  # noqa: B018  raises if it is not a number
    except ValueError:
        raise FetchError("the server led to a broken address; stopped") from None
    if p.scheme != "https":
        raise FetchError("the server led to an address without encryption; stopped")
    return q


def read_token():
    t, f = os.environ.get("EARTHDATA_TOKEN", ""), os.environ.get("EARTHDATA_TOKEN_FILE", "")
    if not t and f:
        try:
            t = Path(f).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            raise FetchError("the file named in EARTHDATA_TOKEN_FILE cannot be read") from None
    t = t.strip()
    if not t:
        raise FetchError("no token: set EARTHDATA_TOKEN, or EARTHDATA_TOKEN_FILE to the path of a file that holds it")
    if not (t.isascii() and t.isprintable()) or " " in t:
        raise FetchError("the token must be one word on one line")
    return t


def download(url, folder):
    """Stores one HDF5 file in the folder and returns its path."""
    if not trusted(url):
        raise FetchError("the address is not an https address of NASA or ASF; nothing was sent")
    name = os.path.basename(urlsplit(url).path)
    if not name.endswith(".h5") or name.startswith("."):
        raise FetchError("the address does not name an .h5 file")
    token, target, folder = read_token(), url, Path(folder)
    opener = urllib.request.build_opener(_NoRedirect)
    for _ in range(8):
        q = urllib.request.Request(target, headers={"User-Agent": "slopewatch"})
        if trusted(target):
            q.add_unredirected_header("Authorization", f"Bearer {token}")
        try:
            with opener.open(q, timeout=120) as r:
                return _store(r, folder, name)
        except urllib.error.HTTPError as e:
            code, where = e.code, e.headers.get("Location")
            e.close()
        except (OSError, ValueError, http.client.HTTPException) as e:
            raise FetchError(f"the connection failed ({type(e).__name__})") from None
        if code not in (301, 302, 303, 307, 308) or not where:
            hint = "; the token may be wrong or expired, or the data terms are not yet accepted in the account" if code in (401, 403) else ""
            raise FetchError(f"the server answered {code}{hint}")
        target = _join(target, where)
    raise FetchError("too many redirects")


def _store(r, folder, name):
    first = r.read(len(HDF5))
    if first != HDF5:
        raise FetchError("the answer is not an HDF5 file (often a login page); nothing was stored")
    size = r.headers.get("Content-Length")
    folder.mkdir(parents=True, exist_ok=True)
    part, n = folder / (name + ".part"), len(first)
    try:
        with open(part, "wb") as f:
            f.write(first)
            while b := r.read(1 << 20):
                f.write(b)
                n += len(b)
        if size is not None and n != int(size):
            raise FetchError(f"the download broke off after {n} of {size} bytes")
        os.replace(part, folder / name)
    finally:
        part.unlink(missing_ok=True)
    return folder / name
