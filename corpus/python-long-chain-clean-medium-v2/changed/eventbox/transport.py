"""Sends one signed request and reports what came back."""

from __future__ import annotations

import re
import socket
import ssl
import threading
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException, HTTPSConnection

from eventbox.targets import NoPublicAddress, parse_target, resolve_public

# For each network operation, and for the exchange as a whole once the host is resolved.
STEP_SECONDS = 10.0
TOTAL_SECONDS = 20.0
WHOLE_SECONDS = re.compile(r"[0-9]{1,9}")


@dataclass(frozen=True, slots=True)
class Outcome:
    """Either the receiver's status, or the reason there is none."""

    status: int | None = None
    error: str | None = None
    retry_after: int | None = None

    @property
    def accepted(self) -> bool:
        return self.status is not None and 200 <= self.status < 300


class PinnedConnection(HTTPSConnection):
    """Connects to an address that was already checked, and verifies the host's certificate.

    Resolving the host again here could give a different address from the one checked.
    """

    def __init__(self, host: str, address: str, tls: ssl.SSLContext) -> None:
        super().__init__(host, timeout=STEP_SECONDS, context=tls)
        self._address = address
        self._tls = tls

    def connect(self) -> None:
        plain = socket.create_connection((self._address, self.port), STEP_SECONDS)
        # The handshake waits until self.sock is set, so that the time limit covers it.
        self.sock = self._tls.wrap_socket(
            plain, server_hostname=self.host, do_handshake_on_connect=False
        )
        self.sock.do_handshake()


class Sender:
    def __init__(
        self,
        resolve: Callable[[str], str] = resolve_public,
        connect: Callable[[str, str, ssl.SSLContext], HTTPConnection] = PinnedConnection,
    ) -> None:
        self._resolve = resolve
        self._connect = connect
        self._tls = ssl.create_default_context()

    def post(self, url: str, body: bytes, headers: dict[str, str]) -> Outcome:
        """Send the body once. Redirects are not followed; they are reported as they are."""
        target = parse_target(url)
        try:
            address = self._resolve(target.host)
            connection = self._connect(target.host, address, self._tls)
            return exchange(connection, target.path, body, headers)
        except (OSError, HTTPException) as error:
            return Outcome(error=describe(error))


def exchange(
    connection: HTTPConnection,
    path: str,
    body: bytes,
    headers: dict[str, str],
    total_seconds: float = TOTAL_SECONDS,
) -> Outcome:
    """Post the body and read the response's status and headers, within a total time limit.

    A socket timeout restarts with every byte, so a slow receiver could otherwise hold the
    worker for hours. The body is never read, and an early 102 or 103 counts as the response.
    """
    expired = threading.Event()

    def cut_off() -> None:
        expired.set()
        sock = connection.sock
        if sock is not None:
            with suppress(OSError):
                # SSLSocket.shutdown also drops its TLS state, which the thread that is
                # reading still needs, so shut down only the socket underneath.
                socket.socket.shutdown(sock, socket.SHUT_RDWR)

    timer = threading.Timer(total_seconds, cut_off)
    timer.daemon = True
    timer.start()
    try:
        connection.request("POST", path, body, {"content-type": "application/json", **headers})
        response = connection.getresponse()
        outcome = Outcome(
            status=response.status, retry_after=parse_retry_after(response.getheader("retry-after"))
        )
        response.close()
    except (OSError, HTTPException):
        if not expired.is_set():
            raise
    finally:
        timer.cancel()
        connection.close()
    if expired.is_set():
        # Headers that were cut short can look complete.
        raise TimeoutError
    return outcome


def parse_retry_after(value: str | None) -> int | None:
    """Read a delay in seconds. The date form is ignored, and the usual delay applies."""
    digits = (value or "").strip()
    return int(digits) if WHOLE_SECONDS.fullmatch(digits) else None


def describe(error: Exception) -> str:
    """A short reason for the dead-letter list, without addresses or other internals."""
    if isinstance(error, NoPublicAddress):
        return "no public IPv4 address was found for the host"
    if isinstance(error, TimeoutError):
        return "the receiver took too long"
    if isinstance(error, OSError):
        return "the connection failed"
    return "the response was not valid HTTP"
