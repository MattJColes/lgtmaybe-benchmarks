from __future__ import annotations

import base64
import socket
import threading
import time
from http.client import HTTPConnection

import pytest

from eventbox.app import build_apis, build_worker
from eventbox.errors import Invalid, NotAllowed
from eventbox.receiver import NotGenuine, verify
from eventbox.settings import load_settings
from eventbox.signing import Signer
from eventbox.targets import NoPublicAddress, is_public, parse_target, resolve_public
from eventbox.transport import Outcome, Sender, exchange


@pytest.fixture
def receiver():
    """Starts a one-request server that answers with the given chunks, a little apart."""
    with socket.create_server(("127.0.0.1", 0)) as server:

        def start(*chunks):
            def answer():
                client, _ = server.accept()
                with client:
                    request = b""
                    while not request.endswith(b"{}"):
                        request += client.recv(65_536)
                    for chunk in chunks:
                        try:
                            client.sendall(chunk)
                        except OSError:
                            return
                        time.sleep(0.05)

            threading.Thread(target=answer, daemon=True).start()
            return HTTPConnection("127.0.0.1", server.getsockname()[1], timeout=5)

        yield start


def test_the_status_and_requested_wait_are_reported(receiver):
    connection = receiver(b"HTTP/1.1 503 Busy\r\nRetry-After: 90\r\n\r\n")
    assert exchange(connection, "/", b"{}", {}) == Outcome(status=503, retry_after=90)


def test_a_trickled_response_is_cut_off(receiver):
    connection = receiver(b"HTTP/1.1 200 OK\r\n", *[b"x: y\r\n"] * 60)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        exchange(connection, "/", b"{}", {}, total_seconds=0.2)
    assert time.monotonic() - started < 2


def test_internal_hosts_are_never_called(monkeypatch):
    def lookup(*_):
        return [(0, 0, 0, "", (address, 443)) for address in ("93.184.216.34", "10.0.0.5")]

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    with pytest.raises(NoPublicAddress):
        resolve_public("hooks.example.com")
    sender = Sender(connect=lambda *_: pytest.fail("connected"))
    outcome = sender.post("https://hooks.example.com/", b"{}", {})
    assert outcome == Outcome(error="no public IPv4 address was found for the host")


def test_only_public_addresses_count_as_public():
    assert is_public("93.184.216.34")
    for address in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "100.64.0.1", "224.0.1.1"):
        assert not is_public(address)


def test_urls_are_checked():
    assert parse_target("https://Hooks.example.com?a=1").path == "/?a=1"
    for url in (
        "http://hooks.example.com/",
        "https://hooks.example.com:8443/",
        "https://ana:pw@hooks.example.com/",
        "https://hooks.example.com/a b",
        "https://[::1]/",
        "https:///path",
        None,
    ):
        with pytest.raises(Invalid):
            parse_target(url)


def test_altered_old_or_unsigned_requests_are_not_genuine():
    signer = Signer(bytes(32))
    secret = signer.secret("hook", 1)
    headers = signer.headers("m1", b"{}", "hook", [1], 1_000_999)
    assert verify(secret, {name.title(): value for name, value in headers.items()}, b"{}", 1_300)
    for changed, body, now in (
        ({}, b"{ }", 1_000),
        ({}, b"{}", 1_301),
        ({"webhook-id": "m2"}, b"{}", 1_000),
        ({"webhook-signature": "v1,\xe9"}, b"{}", 1_000),
        ({"webhook-timestamp": "soon"}, b"{}", 1_000),
    ):
        with pytest.raises(NotGenuine):
            verify(secret, headers | changed, body, now)


def test_the_service_starts_from_its_settings(tmp_path):
    key = base64.b64encode(bytes(range(32))).decode()
    path = str(tmp_path / "events.db")
    settings = load_settings({"EVENTBOX_DATABASE": path, "EVENTBOX_SERVICE_KEY": key})
    assert settings.service_key == bytes(range(32))
    assert "service_key" not in repr(settings)
    with pytest.raises(NotAllowed):
        build_apis(settings).webhooks.list_webhooks("ana", "acme")
    assert not build_worker(settings).run_once()
    for wrong in ("", "not base64"):
        with pytest.raises(ValueError, match="EVENTBOX_SERVICE_KEY"):
            load_settings({"EVENTBOX_DATABASE": path, "EVENTBOX_SERVICE_KEY": wrong})
