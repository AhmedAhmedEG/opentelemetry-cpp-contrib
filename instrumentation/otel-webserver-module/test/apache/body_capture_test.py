#!/usr/bin/env python3
"""Verify request/response body capture in a running Docker Apache test container.

Usage: python body_capture_test.py [container-name]
The container must use the osstream exporter with unbuffered stdout.
Its original OpenTelemetry configuration is restored after the checks.
"""
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid

CONTAINER = sys.argv[1] if len(sys.argv) > 1 else "otel-apache-rhel8-test"
CONFIG = "/etc/httpd/conf.d/opentelemetry.conf"
LIMIT = 16 * 1024
# Echoes the request body; X-Reply-* request headers shape the response.
BACKEND = r'''
from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer
import gzip, StringIO
class Echo(BaseHTTPRequestHandler):
    def do_POST(self):
        data = self.rfile.read(int(self.headers.get('Content-Length', 0))) or '{"empty":true}'
        self.send_response(int(self.headers.get('X-Reply-Status', 200)))
        self.send_header('Content-Type', self.headers.get('X-Reply-Type', 'application/json'))
        if self.headers.get('X-Reply-Gzip'):
            out = StringIO.StringIO()
            stream = gzip.GzipFile(fileobj=out, mode='wb')
            stream.write(data)
            stream.close()
            data = out.getvalue()
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(data)
    do_GET = do_HEAD = do_POST
    def log_message(self, *args): pass
HTTPServer(('127.0.0.1', 8766), Echo).serve_forever()
'''
SLOW_CGI = """#!/bin/sh
printf 'Content-Type: application/json\\r\\n\\r\\n{"part":1,'
sleep 2
printf '"part":2}'
"""


def docker(*args, **kwargs):
    return subprocess.check_output(["docker", *args], stderr=subprocess.STDOUT, **kwargs)


original = docker("exec", CONTAINER, "cat", CONFIG).decode()
prefixes = ("apachemodulecapture", "apachemoduletraceroutes")
base = "\n".join(l for l in original.splitlines() if not l.lower().startswith(prefixes)) + """
ApacheModuleCaptureQueryParameters ON
ApacheModuleTraceRoutes /body
ProxyPass /body/down/ http://127.0.0.1:1/
ProxyPass /body/errordoc/ http://127.0.0.1:1/
ProxyPass /body/static !
ProxyPass /body/cgi !
ProxyPass /body/ http://127.0.0.1:8766/
ProxyPass /bodyless/ http://127.0.0.1:8766/
Alias /body/static /tmp/otel-body
ScriptAlias /body/cgi /tmp/otel-body/slow.cgi
<Directory /tmp/otel-body>
    Require all granted
</Directory>
<Location /body/errordoc/>
    ErrorDocument 503 /body/static/error.json
</Location>
<Location /body/deflate/>
    SetOutputFilter DEFLATE
</Location>
<Location /body/inflate/>
    SetInputFilter DEFLATE
    SetOutputFilter INFLATE;DEFLATE
</Location>
"""
ON = "ApacheModuleCaptureRequestBody ON\nApacheModuleCaptureResponseBody ON\n"

with tempfile.TemporaryDirectory(prefix="otel-body-") as directory:
    work = Path(directory)

    def put(name, data, target):
        (work / name).write_bytes(data.encode() if isinstance(data, str) else data)
        docker("cp", str(work / name), CONTAINER + ":" + target)

    def configure(extra):
        put("opentelemetry.conf", base + extra, CONFIG)
        docker("exec", CONTAINER, "httpd", "-t")
        docker("restart", CONTAINER)
        docker("exec", "-d", CONTAINER, "python", "/tmp/otel-body/backend.py")
        for _ in range(50):
            try:
                docker("exec", CONTAINER, "curl", "-fsS", "http://localhost:8766/")
                docker("exec", CONTAINER, "curl", "-sS", "http://localhost/")
                return
            except subprocess.CalledProcessError:
                time.sleep(0.1)
        raise AssertionError("Fixture did not start")

    def request(path, body=None, content_type="application/json", headers=(), args=(), traced=True):
        """Return (response bytes, SERVER span text or None)."""
        marker = uuid.uuid4().hex
        command = ["exec", CONTAINER, "curl", "-sS", *args]
        for header in headers:
            command += ["-H", header]
        if body is not None:
            put("payload", body, "/tmp/otel-body/payload")
            command += ["-H", "Content-Type: " + content_type, "-H", "Expect:",
                        "--data-binary", "@/tmp/otel-body/payload"]
        output = docker(*command, "http://localhost" + path + "?t=" + marker)
        for _ in range(50 if traced else 10):
            time.sleep(0.1)
            logs = docker("logs", CONTAINER).decode("utf-8")
            for block in re.split(r"(?m)^\{\s*$", logs):
                if "url.query: t=" + marker in block and re.search(r"span kind\s*:\s*Server", block):
                    return output, block
        assert not traced, "Span was not exported for " + path
        return output, None

    def attribute(span, key):
        match = re.search(r"(?m)^\s*" + re.escape(key) + r": (.*)$", span)
        return match.group(1) if match else None

    def bodies(span):
        return (attribute(span, "http.request.body.content"), attribute(span, "http.response.body.content"))

    try:
        docker("exec", CONTAINER, "mkdir", "-p", "/tmp/otel-body")
        put("backend.py", BACKEND, "/tmp/otel-body/backend.py")
        put("slow.cgi", SLOW_CGI, "/tmp/otel-body/slow.cgi")
        put("file.json", '{"static":true}', "/tmp/otel-body/file.json")
        put("error.json", '{"error":"fallback"}', "/tmp/otel-body/error.json")
        docker("exec", CONTAINER, "chmod", "-R", "a+rx", "/tmp/otel-body")
        body = '{"user":"caf\u00e9","n":1}'

        configure("")
        output, span = request("/body/echo", body)
        assert output == body.encode() and bodies(span) == (None, None), span
        print("PASS: both directions default to OFF")

        configure(ON)
        output, span = request("/body/echo", body)
        assert output == body.encode() and bodies(span) == (body, body), span
        print("PASS: JSON bodies captured by default type; traffic unchanged")

        _, span = request("/body/echo", body, "Application/JSON ; charset=utf-8", ["X-Reply-Type: text/html"])
        assert bodies(span) == (body, None), span
        _, span = request("/body/echo", body, "text/plain")
        assert bodies(span) == (None, body), span
        _, span = request("/body/echo", body, "application/problem+json")
        assert bodies(span) == (None, body), span
        print("PASS: each direction is filtered by its own content type")

        untraced = json.dumps({"untraced": uuid.uuid4().hex})
        output, span = request("/bodyless/echo", untraced, traced=False)
        assert output == untraced.encode() and span is None
        assert untraced not in docker("logs", CONTAINER).decode()
        print("PASS: routes outside TraceRoutes are not captured")

        large = json.dumps({"x": "a" * 200000})
        output, span = request("/body/echo", large)
        assert output == large.encode()
        assert bodies(span) == (large[:LIMIT], large[:LIMIT])
        assert "truncated" not in span  # cut in place, no extra attribute
        multibyte = '"' + "\u20ac" * 10000 + '"'  # the limit falls inside a character
        output, span = request("/body/echo", multibyte)
        expected = multibyte.encode()[:LIMIT].decode("utf-8", "ignore")
        assert output == multibyte.encode() and bodies(span) == (expected, expected)
        exact = "b" * LIMIT
        _, span = request("/body/echo", exact)
        assert bodies(span) == (exact, exact)
        _, span = request("/body/echo", large, args=["-H", "Transfer-Encoding: chunked"])
        assert bodies(span)[0] == large[:LIMIT]
        print("PASS: 16 KiB limit truncates only the attributes, on a character boundary")

        output, span = request("/body/echo", b'{"bad":"\xff\xe2\x82"}')
        assert output == b'{"bad":"\xff\xe2\x82"}'
        assert bodies(span) == ('{"bad":"\ufffd\ufffd"}',) * 2, span
        print("PASS: invalid UTF-8 is replaced in telemetry only")

        def until_compressed(path, payload, headers):
            # mod_deflate itself compresses these small responses only
            # sometimes. Capture must be readable in both cases.
            for _ in range(60):
                output, span = request(path, payload, headers=["Accept-Encoding: gzip", *headers])
                compressed = output.startswith(b"\x1f\x8b")
                assert (gzip.decompress(output) if compressed else output) == body.encode()
                assert bodies(span) == (body, body), span
                if compressed:
                    return
            raise AssertionError("Apache never compressed " + path)

        until_compressed("/body/deflate/echo", body, [])
        output, span = request("/body/echo", body, headers=["X-Reply-Gzip: 1"])
        assert gzip.decompress(output) == body.encode() and bodies(span) == (body, None), span
        _, span = request("/body/echo", gzip.compress(body.encode()), headers=["Content-Encoding: gzip"])
        assert bodies(span)[0] is None, span
        until_compressed("/body/inflate/echo", gzip.compress(body.encode()),
                         ["Content-Encoding: gzip", "X-Reply-Gzip: 1"])
        print("PASS: Apache-side compression is readable; opaque compressed bodies are skipped")

        output, span = request("/body/static/file.json")
        assert output == b'{"static":true}' and bodies(span) == (None, '{"static":true}'), span
        _, span = request("/body/static/file.json", args=["-I"])
        assert bodies(span) == (None, None), span
        _, span = request("/body/echo", body, headers=["X-Reply-Status: 422"])
        assert bodies(span) == (body, body) and attribute(span, "http.response.status_code") == "422", span
        output, span = request("/body/down/x", body)
        assert b"Service Unavailable" in output and bodies(span)[1] is None, span
        output, span = request("/body/errordoc/x", body)
        assert output == b'{"error":"fallback"}' and bodies(span)[1] == '{"error":"fallback"}', span
        print("PASS: static files, HEAD, backend errors and error documents")

        output, span = request("/body/cgi", args=["-N", "-w", "\n%{time_starttransfer}"])
        payload, first_byte = output.decode().rsplit("\n", 1)
        assert payload == '{"part":1,"part":2}' and bodies(span)[1] == payload, span
        assert float(first_byte) < 1.5, "capture delayed a streamed response: " + first_byte
        print("PASS: slow responses are still streamed")

        configure(ON + 'ApacheModuleCaptureBodyContentTypes " Text/Plain , application/xml"\n' + """
<Location /body/only-request/>
    ApacheModuleCaptureResponseBody OFF
</Location>
<Location /body/none/>
    ApacheModuleCaptureBodyContentTypes ""
</Location>
""")
        _, span = request("/body/echo", "hello", "text/plain", ["X-Reply-Type: application/xml"])
        assert bodies(span) == ("hello", "hello"), span
        _, span = request("/body/echo", body)
        assert bodies(span) == (None, None), span
        _, span = request("/body/only-request/echo", "hello", "text/plain", ["X-Reply-Type: text/plain"])
        assert bodies(span) == ("hello", None), span
        _, span = request("/body/none/echo", "hello", "text/plain", ["X-Reply-Type: text/plain"])
        assert bodies(span) == (None, None), span
        print("PASS: custom type list replaces the default; Location overrides apply")

        for bad in ["ApacheModuleCaptureRequestBody yes", "ApacheModuleCaptureResponseBody 1",
                    "ApacheModuleCaptureBodyContentTypes text/plain, text/html"]:
            put("opentelemetry.conf", base + bad + "\n", CONFIG)
            try:
                docker("exec", CONTAINER, "httpd", "-t")
            except subprocess.CalledProcessError:
                continue
            raise AssertionError("Invalid configuration accepted: " + bad)
        print("PASS: invalid values are rejected by httpd -t")
    finally:
        put("opentelemetry.conf", original, CONFIG)
        docker("restart", CONTAINER)
        docker("exec", CONTAINER, "httpd", "-t")
