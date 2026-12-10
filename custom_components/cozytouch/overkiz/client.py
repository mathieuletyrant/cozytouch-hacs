"""Atlantic's Overkiz server, read and never written.

`read_setup` is the dump's : one login, one read, one logout. `Connection`
is the poll's, and keeps its session open. See docs/decisions.md.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout

ENDPOINT = "https://ha110-1.overkiz.com/enduser-mobile-web/enduserAPI"

REQUEST_TIMEOUT = ClientTimeout(total=30)


@dataclass
class SetupAnswer:
    """What the server said at each step, and the setup if it gave one."""

    login: int | None = None
    status: int | None = None
    error: str | None = None
    setup: dict | None = None


async def _error_code(response: ClientResponse) -> str | None:
    """The server's own word for a refusal, without its sentence."""
    try:
        body = await response.json(content_type=None)
    except ValueError:
        return None
    return body.get("errorCode") if isinstance(body, dict) else None


async def _logout(session: ClientSession) -> None:
    try:
        async with session.post(f"{ENDPOINT}/logout", timeout=REQUEST_TIMEOUT):
            pass
    except (TimeoutError, ClientError):
        pass


async def read_setup(session: ClientSession, jwt: str) -> SetupAnswer:
    """Open a session with Atlantic's token, read the setup and close it.

    The session has to keep cookies : the login answers with one, and the
    read is refused without it.
    """
    answer = SetupAnswer()

    try:
        async with session.post(
            f"{ENDPOINT}/login", data={"jwt": jwt}, timeout=REQUEST_TIMEOUT
        ) as response:
            answer.login = response.status
            if response.status != 200:
                answer.error = await _error_code(response)
                return answer

        try:
            async with session.get(
                f"{ENDPOINT}/setup", timeout=REQUEST_TIMEOUT
            ) as response:
                answer.status = response.status
                if response.status != 200:
                    answer.error = await _error_code(response)
                    return answer

                setup = await response.json(content_type=None)
                answer.setup = setup if isinstance(setup, dict) else None
        finally:
            await _logout(session)
    except (TimeoutError, ClientError, ValueError) as err:
        answer.error = type(err).__name__

    return answer


class Refused(Exception):
    """The server would not open a session, or would not answer in one."""


class Unreachable(Exception):
    """The server did not answer, or answered something unreadable."""


class Connection:
    """A session kept open, opened again once when the server drops it.

    `fetch_jwt` is asked for a fresh token at every login : the one Atlantic
    hands out is short-lived, and the session outlasts it.
    """

    def __init__(
        self,
        session: ClientSession,
        fetch_jwt: Callable[[], Awaitable[str | None]],
    ) -> None:
        """Hold a session that keeps cookies, and nothing opened yet."""
        self._session = session
        self._fetch_jwt = fetch_jwt
        self._open = False

    async def _login(self) -> None:
        jwt = await self._fetch_jwt()
        if jwt is None:
            raise Unreachable("no token")

        async with self._session.post(
            f"{ENDPOINT}/login", data={"jwt": jwt}, timeout=REQUEST_TIMEOUT
        ) as response:
            if response.status != 200:
                raise Refused(await _error_code(response) or str(response.status))

        self._open = True

    async def _get(self, path: str) -> tuple[int, Any]:
        async with self._session.get(
            f"{ENDPOINT}/{path}", timeout=REQUEST_TIMEOUT
        ) as response:
            if response.status != 200:
                return response.status, await _error_code(response)
            return 200, await response.json(content_type=None)

    async def devices(self) -> list[dict]:
        """Every device with its states, as the server holds them now."""
        try:
            if not self._open:
                await self._login()

            status, body = await self._get("setup/devices")
            if status == 401:
                self._open = False
                await self._login()
                status, body = await self._get("setup/devices")
        except (TimeoutError, ClientError, ValueError) as err:
            raise Unreachable(type(err).__name__) from err

        if status == 401:
            self._open = False
            raise Refused(body or "401")
        if status != 200 or not isinstance(body, list):
            raise Unreachable(str(body or status))

        return body

    async def close(self) -> None:
        """Give the session back to the server, if one is open."""
        if self._open:
            self._open = False
            await _logout(self._session)
