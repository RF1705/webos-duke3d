"""Run against the loopback-only C++ fixture."""
import http.client
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode


def call(op, name="", data=b"", volume="TV", path="", to="", expected=200, pin="12345678"):
    query = urlencode(dict(op=op, name=name, id=volume, path=path, to=to))
    conn = http.client.HTTPConnection("127.0.0.1", 18994, timeout=5)
    conn.request("POST", "/api?"+query, data, {"X-PIN": pin})
    response = conn.getresponse()
    content = response.read()
    conn.close()
    assert response.status == expected, (op, response.status, content[:80])
    return content


with tempfile.TemporaryDirectory() as tmp:
    tv = Path(tmp)/"tv"
    usb = Path(tmp)/"usb"
    (Path(tmp)/"tv-ro").mkdir(mode=0o555)
    proc = subprocess.Popen([sys.argv[1], tv, usb])
    try:
        time.sleep(.25)
        assert proc.poll() is None
        call("roots", pin="wrong", expected=403)
        assert b"USB" in call("roots")
        assert call("list", volume="RO").startswith(b"0\t")
        call("upload", "test", b"no", volume="RO", expected=400)
        payload = os.urandom(2**21)
        call("upload", "DUKE3D.GRP", payload)
        assert call("list").splitlines()[0].endswith(b"\t1")
        call("select")
        call("upload", "DUKE3D.GRP", b"no", expected=400)
        call("copy", "DUKE3D.GRP", to="USB")
        assert call("download", "DUKE3D.GRP", volume="USB") == payload
        call("mkdir", "maps", volume="USB")
        call("upload", "demo.map", payload, "USB", "maps/")
        call("rename", "demo.map", volume="USB", path="maps/", to="new.map")
        call("delete", "new.map", volume="USB", path="maps/")
        call("delete", "maps", volume="USB")
        (tv/"link").symlink_to(usb)
        for path in ("../", "link/", "/"):
            call("upload", "bad", b"no", path=path, expected=400)
        call("upload", "data-directory.txt", b"no", expected=400)
        with socket.create_connection(("127.0.0.1", 18994)) as conn:
            conn.sendall(b"POST /api?op=upload&id=TV&name=cut HTTP/1.1\r\nHost: localhost\r\nX-PIN: 12345678\r\nContent-Length: 99\r\n\r\nabc")
        time.sleep(.2)
        assert not (tv/"cut").exists() and not list(tv.glob(".nn-upload-*"))
        print("Storage HTTP tests passed")
    finally:
        proc.terminate()
        proc.wait()
