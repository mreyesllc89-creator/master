#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
webhook_log.py - a tiny webhook logger for TradingView alerts (standard library only).

TradingView posts the alert message to  http://SERVER/tv/SECRET ; this script
appends ONE JSON line per request to a file, which `forward_check.py reconcile
--live-log FILE` reads later:

  {"received": "2026-12-16T23:40:03Z", "remote": "52.89.214.238", "body": {...the alert JSON...}}
  {"received": "...", "remote": "...", "raw": "the text, when the alert message was not a JSON object"}

Usage:
  python3 forward_check/webhook_log.py --port 80 --token SECRET --out /path/tv_webhooks.jsonl
      [--bind 0.0.0.0] [--max-body 65536] [--allow-tradingview-only]

  * only  POST /tv/<token>  is accepted (constant-time compare); anything else
    gets 404 with an empty body; the token in a query string is rejected
  * a body longer than --max-body bytes gets 413 and is not read
  * a request without Content-Length (or chunked) gets 411
  * a client that stops sending for 30 s (DEFAULT_TIMEOUT) gets 408 and its
    connection is closed, so a stalled connection cannot hold a thread
  * the response is "200 ok" right after the line is written; bad input never
    crashes the server (errors go to stderr)
  * every line is pure ASCII (json.dumps escapes non-ASCII), so a tool that
    splits on any Unicode line break reads exactly one record per line
  * the request log on stderr never shows the token (it prints <token>)
  * --allow-tradingview-only drops requests whose source IP is not in
    TRADINGVIEW_IPS (404, nothing written). This only works when this script
    is reached DIRECTLY on port 80: behind caddy/nginx (the route to 443)
    every request arrives from 127.0.0.1 and the filter would drop ALL alerts.
    Behind a proxy, put the IP filter in the proxy; this script does not read
    X-Forwarded-For, because any client can forge that header.

TradingView only posts to ports 80 and 443. Run this on port 80 as root (a
systemd unit is in the README) or behind caddy/nginx for 443; there is no TLS
in this script. Make the secret on the server with
  python3 -c "import secrets; print(secrets.token_urlsafe(24))"
and never paste it into a chat.
"""
import argparse
import datetime as _dt
import hmac
import json
import os
import socket
import sys
import threading
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = "1.0"
DEFAULT_TIMEOUT = 30.0   # seconds a client may stall (headers or body) before 408 and disconnect

# TradingView's published list of the IP addresses its webhooks come from
# (help centre article "About webhooks"). It is TradingView's list and may
# change: check the article before relying on --allow-tradingview-only.
TRADINGVIEW_IPS = frozenset([
    "52.89.214.238",
    "34.212.75.30",
    "54.218.53.128",
    "52.32.178.7",
])
DEFAULT_MAX_BODY = 65536
_BAD_TOKEN_CHARS = set("/?#% \t\r\n")


class Config(object):
    def __init__(self, token, out, max_body=DEFAULT_MAX_BODY, tv_only=False, verbose=True,
                 timeout=DEFAULT_TIMEOUT):
        self.token = token
        self.out = out
        self.max_body = int(max_body)
        self.tv_only = bool(tv_only)
        self.verbose = bool(verbose)
        self.timeout = None if timeout is None else float(timeout)
        self.expected_path = ("/tv/" + token).encode("utf-8")


class LineWriter(object):
    """Appends one JSON line per record; one lock for all handler threads.
    The file is opened per write, so the owner may rotate or delete it.
    Lines are pure ASCII (the default json.dumps escaping): U+2028, U+2029,
    U+0085 and the other characters str.splitlines() treats as line breaks
    stay escaped, so a reader that splits lines any way gets one record per
    line and the text round-trips unchanged."""

    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()

    def write(self, record):
        line = json.dumps(record) + "\n"
        with self.lock:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()


def utc_now_text():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stderr(msg):
    try:
        sys.stderr.write("webhook_log: %s\n" % msg)
        sys.stderr.flush()
    except Exception:
        pass


def make_handler(cfg, writer):
    class Handler(BaseHTTPRequestHandler):
        server_version = "tv-webhook-log/" + VERSION
        sys_version = ""
        # BaseHTTPRequestHandler applies this to the socket: a client that
        # stalls while sending headers is dropped by handle_one_request, one
        # that stalls inside the body gets 408 below. Without it a half-sent
        # body held its thread until the client went away.
        timeout = cfg.timeout

        def log_message(self, fmt, *args):
            if cfg.verbose:
                try:
                    text = fmt % args
                except (TypeError, ValueError):
                    text = str(fmt)
                # the request line carries the path, and the path carries the
                # secret: never let it reach stderr / the journal
                _stderr("%s - %s" % (self.client_address[0], text.replace(cfg.token, "<token>")))

        def _reply(self, code, body=b""):
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _not_found(self):
            self._reply(404)

        do_GET = do_HEAD = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _not_found

        def do_POST(self):
            try:
                self._post()
            except Exception as e:  # never crash the server on bad input
                _stderr("error handling a request from %s: %r" % (self.client_address[0], e))
                try:
                    self._reply(500)
                except Exception:
                    pass

        def _post(self):
            remote = self.client_address[0]
            if cfg.tv_only and remote not in TRADINGVIEW_IPS:
                _stderr("dropped a request from %s: not a TradingView address (--allow-tradingview-only)" % remote)
                self._reply(404)
                return
            path = self.path or ""
            if "?" in path or "#" in path:
                self._reply(404)       # the token belongs in the path, never in a query string
                return
            if not hmac.compare_digest(path.encode("utf-8", "replace"), cfg.expected_path):
                self._reply(404)
                return
            if self.headers.get("Transfer-Encoding"):
                self._reply(411)
                return
            cl = self.headers.get("Content-Length")
            if cl is None:
                self._reply(411)
                return
            try:
                n = int(cl.strip())
            except ValueError:
                self._reply(400)
                return
            if n < 0:
                self._reply(400)
                return
            if n > cfg.max_body:
                _stderr("rejected a %d-byte body from %s (--max-body %d)" % (n, remote, cfg.max_body))
                self._reply(413)
                return
            try:
                raw = self.rfile.read(n) if n else b""
            except socket.timeout:
                _stderr("timed out after %ss waiting for the body from %s (Content-Length %d)"
                        % (cfg.timeout, remote, n))
                self.close_connection = True
                self._reply(408)
                return
            if len(raw) < n:
                _stderr("short body from %s: %d of %d bytes" % (remote, len(raw), n))
                self._reply(400)
                return
            text = raw.decode("utf-8", errors="replace")
            # a UTF-8 byte order mark (Windows editors add one when the
            # template is pasted from a file) is not JSON: drop it
            text = text.lstrip("\ufeff")
            rec = OrderedDict([("received", utc_now_text()), ("remote", remote)])
            body = None
            if text.strip():
                try:
                    body = json.loads(text)
                except (ValueError, RecursionError):   # RecursionError: thousands of nested "["
                    body = None
            if isinstance(body, dict):
                rec["body"] = body
            else:
                rec["raw"] = text
            writer.write(rec)
            self._reply(200, b"ok")

    return Handler


class WebhookServer(ThreadingHTTPServer):
    """One thread per request; a deep listen backlog so a burst of alerts
    (several strategies firing on the same candle close) is not refused."""
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 128


def make_server(bind, port, token, out, max_body=DEFAULT_MAX_BODY, tv_only=False, verbose=True,
                timeout=DEFAULT_TIMEOUT):
    """A WebhookServer ready for serve_forever(); port 0 picks a free port
    (server.server_address[1] tells which). timeout: seconds a client may
    stall before 408 / disconnect (None = never, not recommended)."""
    cfg = Config(token, out, max_body, tv_only, verbose, timeout)
    writer = LineWriter(out)
    return WebhookServer((bind, int(port)), make_handler(cfg, writer))


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("Input error: %s\n" % message)
        sys.exit(3)


def build_parser():
    p = _Parser(prog="webhook_log.py",
                description="Log TradingView webhook alerts, one JSON line per request, for "
                            "forward_check.py reconcile --live-log. Accepts only POST /tv/<token>; a client "
                            "that stalls for %ds gets 408; the token never appears in the request log."
                            % int(DEFAULT_TIMEOUT))
    p.add_argument("--port", type=int, default=80, help="TCP port (default 80; TradingView posts to 80 and 443 only)")
    p.add_argument("--token", required=True, help="the secret in the URL path: http://SERVER/tv/<token>")
    p.add_argument("--out", required=True, help="JSON lines file to append to")
    p.add_argument("--bind", default="0.0.0.0", help="address to listen on (default 0.0.0.0)")
    p.add_argument("--max-body", dest="max_body", type=int, default=DEFAULT_MAX_BODY,
                   help="largest request body in bytes; bigger gets 413 (default 65536)")
    p.add_argument("--allow-tradingview-only", dest="tv_only", action="store_true",
                   help="drop requests not coming from TradingView's published webhook addresses. Only for a "
                        "port 80 exposed DIRECTLY: behind caddy/nginx every request comes from 127.0.0.1 and "
                        "this would drop ALL alerts; filter by IP in the proxy instead (X-Forwarded-For is not "
                        "trusted here)")
    return p


def main(argv=None):
    opts = build_parser().parse_args(argv)
    token = opts.token
    if not token or any(c in _BAD_TOKEN_CHARS for c in token):
        sys.stderr.write("Input error: --token must be non-empty and contain no / ? # %% or whitespace "
                         "(make one with: python3 -c \"import secrets; print(secrets.token_urlsafe(24))\")\n")
        return 3
    if len(token) < 16:
        _stderr("warning: the token is short (%d characters); 24+ random characters are safer" % len(token))
    if opts.max_body < 1:
        sys.stderr.write("Input error: --max-body must be at least 1\n")
        return 3
    if not (0 <= opts.port <= 65535):
        sys.stderr.write("Input error: --port must be 0..65535\n")
        return 3
    try:
        with open(opts.out, "a", encoding="utf-8"):
            pass
    except OSError as e:
        sys.stderr.write("Input error: cannot open %s for appending: %s\n" % (opts.out, e))
        return 3
    try:
        srv = make_server(opts.bind, opts.port, token, opts.out, opts.max_body, opts.tv_only, verbose=True)
    except OSError as e:
        sys.stderr.write("Input error: cannot listen on %s:%d: %s (port 80 needs root or a capability)\n"
                         % (opts.bind, opts.port, e))
        return 3
    host, port = srv.server_address[0], srv.server_address[1]
    _stderr("listening on %s:%d, POST /tv/<token> only, appending to %s%s"
            % (host, port, os.path.abspath(opts.out),
               "; only TradingView's published addresses are accepted" if opts.tv_only else ""))
    if opts.tv_only and opts.bind in ("127.0.0.1", "localhost", "::1"):
        _stderr("warning: --allow-tradingview-only with --bind %s: behind a proxy every request comes from the "
                "proxy's address, so this filter will drop ALL alerts; filter by IP in the proxy instead"
                % opts.bind)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        _stderr("stopped")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
