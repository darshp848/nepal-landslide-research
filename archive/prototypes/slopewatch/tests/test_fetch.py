"""A fake token against a fake NASA and a fake outside host, over real TLS. The code under test is the real one, host check included."""
import http.server
import logging
import os
import socket
import ssl
import subprocess
import sys
import threading

import pytest

from slopewatch import cli, fetch

TOKEN = "FAKE.eyJ0b2tlbiI6ImZha2UifQ.do-not-leak-1234567890"
NASA = "https://nisar.asf.earthdatacloud.nasa.gov"
NAME = "NISAR_L2_UR_GOFF_030_098_A_016_031_4000_SH_20260912T233918_20260912T233952_20260924T233918_20260924T233952_P05023_F_F_J_001"
BODY = b"\x89HDF\r\n\x1a\n" + b"made up" * 1000


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Every host name leads to one local TLS server that writes down what it was sent."""
    crt, key = tmp_path / "c.pem", tmp_path / "k.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", crt, "-days", "1", "-subj", "/CN=fake",
                    "-addext", "subjectAltName=DNS:*.asf.earthdatacloud.nasa.gov,DNS:urs.earthdata.nasa.gov,DNS:signed.cloudfront.net,DNS:asf.nasa.gov.evil.example"],
                   check=True, capture_output=True)
    seen, answers = [], {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.headers["Host"], self.path, self.headers.get("Authorization")))
            code, head, body = answers.get((self.headers["Host"], self.path), (404, {}, b"no"))
            self.send_response(code)
            for k, v in head.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    c.load_cert_chain(crt, key)
    srv.socket = c.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    real = socket.create_connection
    monkeypatch.setattr(socket, "create_connection", lambda addr, *a, **k: real(("127.0.0.1", srv.server_port), *a, **k))
    for k in list(os.environ):
        if k.lower().endswith("_proxy") or k.startswith("EARTHDATA"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("SSL_CERT_FILE", str(crt))
    out = tmp_path / "out"
    out.mkdir()
    yield type("W", (), dict(seen=seen, answers=answers, out=out, tmp=tmp_path))
    srv.shutdown()


def leaks(folder):
    return [p for p in folder.rglob("*") if p.is_file() and (TOKEN.encode() in p.read_bytes() or TOKEN in p.name)]


def test_token_goes_to_nasa_only_and_appears_nowhere(world, monkeypatch, capfd, caplog):
    caplog.set_level(logging.DEBUG)
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    world.answers[("nisar.asf.earthdatacloud.nasa.gov", f"/{NAME}.h5")] = (307, {"Location": "https://signed.cloudfront.net/f?Signature=secret"}, b"")
    world.answers[("signed.cloudfront.net", "/f?Signature=secret")] = (200, {}, BODY)
    p = fetch.download(f"{NASA}/{NAME}.h5", world.out)
    assert p.read_bytes() == BODY and p.name == f"{NAME}.h5"
    assert [(h, a) for h, _, a in world.seen] == [("nisar.asf.earthdatacloud.nasa.gov", f"Bearer {TOKEN}"), ("signed.cloudfront.net", None)]
    o = capfd.readouterr()
    assert TOKEN not in o.out + o.err + caplog.text and "secret" not in o.out + o.err + caplog.text
    assert leaks(world.tmp) == []


@pytest.mark.parametrize("url", ["https://asf.nasa.gov.evil.example/a.h5", "http://nisar.asf.earthdatacloud.nasa.gov/a.h5", "https://nasa.gov@evil.example/a.h5",
                                 "https://evilnasa.gov/a.h5", "https://asf.alaska.edu.evil.example/a.h5"])
def test_first_address_must_be_nasa_or_asf_over_https(world, monkeypatch, url):
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    with pytest.raises(fetch.FetchError):
        fetch.download(url, world.out)
    assert world.seen == []


@pytest.mark.parametrize("target", ["http://nisar.asf.earthdatacloud.nasa.gov/x", "https://asf.nasa.gov.evil.example/x"])
def test_redirects_never_carry_the_token_out(world, monkeypatch, target):
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    world.answers[("nisar.asf.earthdatacloud.nasa.gov", f"/{NAME}.h5")] = (302, {"Location": target}, b"")
    with pytest.raises(fetch.FetchError):
        fetch.download(f"{NASA}/{NAME}.h5", world.out)
    assert all(a is None for h, _, a in world.seen if h != "nisar.asf.earthdatacloud.nasa.gov")


def test_server_that_echoes_the_token(world, monkeypatch, capfd):
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    world.answers[("nisar.asf.earthdatacloud.nasa.gov", f"/{NAME}.h5")] = (401, {"X-Echo": TOKEN}, f"bad token {TOKEN}".encode())
    with pytest.raises(fetch.FetchError) as e:
        fetch.download(f"{NASA}/{NAME}.h5", world.out)
    assert TOKEN not in str(e.value) + repr(e.value) and "401" in str(e.value)
    # an error page sent as a success is not stored either
    world.answers[("nisar.asf.earthdatacloud.nasa.gov", f"/{NAME}.h5")] = (200, {}, f"<html>{TOKEN}</html>".encode())
    with pytest.raises(fetch.FetchError, match="not an HDF5"):
        fetch.download(f"{NASA}/{NAME}.h5", world.out)
    assert leaks(world.tmp) == [] and list(world.out.iterdir()) == []


@pytest.mark.parametrize("where", [f"https://nisar.asf.earthdatacloud.nasa.gov:{TOKEN}/x", f"https://[{TOKEN}/x"])
def test_redirect_to_a_broken_address_that_holds_the_token(world, monkeypatch, capfd, where):
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    world.answers[("nisar.asf.earthdatacloud.nasa.gov", f"/{NAME}.h5")] = (302, {"Location": where}, b"")
    assert cli.main(["--data", str(world.out), "fetch", f"{NASA}/{NAME}.h5"]) == 3
    o = capfd.readouterr()
    assert TOKEN not in o.out + o.err and "slopewatch:" in o.err


def test_answer_that_is_not_http_and_holds_the_token(world, monkeypatch, capfd):
    monkeypatch.setenv("EARTHDATA_TOKEN", TOKEN)
    monkeypatch.setattr(http.server.BaseHTTPRequestHandler, "send_response", lambda self, *a: self.wfile.write(f"{TOKEN} nonsense\r\n\r\n".encode()))
    monkeypatch.setattr(http.server.BaseHTTPRequestHandler, "send_header", lambda self, *a: None)
    monkeypatch.setattr(http.server.BaseHTTPRequestHandler, "end_headers", lambda self: None)
    assert cli.main(["--data", str(world.out), "fetch", f"{NASA}/{NAME}.h5"]) == 3
    o = capfd.readouterr()
    assert TOKEN not in o.out + o.err and "Traceback" not in o.err


def test_token_from_a_file_and_its_absence(world, monkeypatch):
    with pytest.raises(fetch.FetchError, match="EARTHDATA_TOKEN"):
        fetch.read_token()
    f = world.tmp / "my"
    f.write_text(TOKEN + "\n")
    monkeypatch.setenv("EARTHDATA_TOKEN_FILE", str(f))
    assert fetch.read_token() == TOKEN
    f.write_text("two\nlines")
    with pytest.raises(fetch.FetchError) as e:
        fetch.read_token()
    assert "two" not in str(e.value)


def test_a_crash_does_not_show_the_token(world, monkeypatch):
    """The whole program in its own process, with a proxy that refuses: the worst case is an uncaught traceback."""
    env = dict(os.environ, EARTHDATA_TOKEN=TOKEN, HTTPS_PROXY="http://127.0.0.1:9", PYTHONFAULTHANDLER="1")
    r = subprocess.run([sys.executable, "-m", "slopewatch", "--data", str(world.out), "fetch", f"{NASA}/{NAME}.h5"], capture_output=True, text=True, env=env,
                       cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert r.returncode != 0 and TOKEN not in r.stdout + r.stderr
    assert "Traceback" not in r.stderr
    assert leaks(world.tmp) == []


def test_token_as_an_argument_is_not_offered(capsys):
    with pytest.raises(SystemExit):
        cli.main(["fetch", "--token", TOKEN, "x"])
    o = capsys.readouterr()
    assert TOKEN not in o.out + o.err
    assert "--token" not in cli.parser().format_help()
