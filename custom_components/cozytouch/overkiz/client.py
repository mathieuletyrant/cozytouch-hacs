"""Atlantic's Overkiz server : its setup, its devices, and commands to them.

`read_setup` is the dump's : one login, one read, one logout. `Connection`
is the poll's and the writes', and keeps its session open. See
docs/decisions.md.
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


# The sentences the server tells refusals apart by, under one `errorCode`.
# Only these are ever repeated : see docs/decisions.md.
KNOWN_REASONS = (
    "Not authenticated",
    "Too many executions",
    "Too many concurrent requests",
    "Too many requests",
    "Too many attempts with an invalid token",
    "No such user account",
    "No such command",
    "Access denied to gateway",
    "cannot be accessed through this application",
    "No registered event listener",
    "Invalid event listener id",
)
LISTENER_GONE = ("No registered event listener", "Invalid event listener id")
SESSION_DROPPED = "Not authenticated"


def _reason(sentence: object) -> str | None:
    if not isinstance(sentence, str):
        return None
    lowered = sentence.lower()
    return next((known for known in KNOWN_REASONS if known.lower() in lowered), None)


async def _refusal(response: ClientResponse) -> tuple[str | None, str | None]:
    """The server's code for a refusal, and its reason where it is a known one."""
    try:
        body = await response.json(content_type=None)
    except ValueError:
        return None, None
    if not isinstance(body, dict):
        return None, None
    return body.get("errorCode"), _reason(body.get("error"))


async def _error_code(response: ClientResponse) -> str | None:
    """The server's own word for a refusal, without its sentence."""
    code, reason = await _refusal(response)
    if code and reason:
        return f"{code}: {reason}"
    return code or reason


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


def _dropped(answer: object) -> bool:
    """Whether a 401's answer is the one a session that ended gets."""
    return not isinstance(answer, str) or ": " not in answer or (
        answer.endswith(SESSION_DROPPED)
    )


class Refused(Exception):
    """The server would not open a session, or would not answer in one."""


class Unreachable(Exception):
    """The server did not answer, or answered something unreadable."""


class Failed(Exception):
    """The server would not take a command."""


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
        self._listener: str | None = None
        # How many sessions were opened : a new one has seen no event.
        self.sessions = 0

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
        self._listener = None
        self.sessions += 1

    async def _request(
        self, method: str, path: str, body: Any = None
    ) -> tuple[int, Any]:
        async with self._session.request(
            method, f"{ENDPOINT}/{path}", json=body, timeout=REQUEST_TIMEOUT
        ) as response:
            if response.status not in (200, 204):
                return response.status, await _error_code(response)
            return 200, await response.json(content_type=None)

    async def _ask(self, method: str, path: str, body: Any = None) -> tuple[int, Any]:
        """One request in a session, opened again once if the server dropped it.

        A 401 is the server saying it did nothing, so asking again is safe
        for a command too. Only a dropped session is worth a new login : the
        server also answers 401 to say too many, and to an account it does
        not know.
        """
        try:
            if not self._open:
                await self._login()

            status, answer = await self._request(method, path, body)
            if status == 401 and _dropped(answer):
                self._open = False
                await self._login()
                status, answer = await self._request(method, path, body)
        except (TimeoutError, ClientError, ValueError) as err:
            raise Unreachable(type(err).__name__) from err

        if status == 401:
            if _dropped(answer):
                self._open = False
            raise Refused(answer or "401")

        return status, answer

    async def devices(self) -> list[dict]:
        """Every device with its states, as the server holds them now."""
        status, body = await self._ask("GET", "setup/devices")
        if status != 200 or not isinstance(body, list):
            raise Unreachable(str(body or status))

        return body

    async def setup(self) -> SetupAnswer:
        """The whole setup, for a dump, read in the session already open."""
        try:
            status, body = await self._ask("GET", "setup")
        except Refused as err:
            return SetupAnswer(status=401, error=str(err))
        except Unreachable as err:
            return SetupAnswer(error=str(err))

        if status != 200:
            return SetupAnswer(status=status, error=body)
        return SetupAnswer(status=200, setup=body if isinstance(body, dict) else None)

    async def _listen(self) -> str:
        status, body = await self._ask("POST", "events/register")
        if status != 200 or not isinstance(body, dict) or not body.get("id"):
            raise Unreachable(str(body if isinstance(body, str) else status))
        self._listener = body["id"]
        return body["id"]

    async def events(self) -> list[dict]:
        """What changed since the last call, as the server's events.

        The listener is registered on the first call of a session, and once
        more when the server says it no longer knows it. See
        docs/decisions.md.
        """
        for attempt in range(2):
            listener = self._listener or await self._listen()
            status, body = await self._ask("POST", f"events/{listener}/fetch")
            if status == 200 and isinstance(body, list):
                return [event for event in body if isinstance(event, dict)]

            gone = isinstance(body, str) and body.endswith(LISTENER_GONE)
            if not gone or attempt:
                raise Unreachable(str(body or status))
            self._listener = None
        return []

    async def execute(self, label: str, actions: list[dict]) -> str:
        """Hand the server a group of commands ; its id for the execution."""
        status, body = await self._ask(
            "POST", "exec/apply", {"label": label, "actions": actions}
        )
        if status != 200 or not isinstance(body, dict) or not body.get("execId"):
            raise Failed(str(body if isinstance(body, str) else status))

        return body["execId"]

    async def running(self, exec_id: str) -> bool:
        """Whether an execution is still among the server's current ones."""
        status, body = await self._ask("GET", f"exec/current/{exec_id}")
        return status == 200 and isinstance(body, dict) and bool(body)

    async def failure(self, exec_id: str) -> str | None:
        """Why an execution that is over failed, None if it did not.

        None too when the history does not answer or does not hold it : not
        knowing is not a failure.
        """
        status, body = await self._ask("GET", "history/executions")
        if status != 200 or not isinstance(body, list):
            return None
        for entry in body:
            if isinstance(entry, dict) and entry.get("id") == exec_id:
                if entry.get("state") != "FAILED":
                    return None
                kind = entry.get("failureType")
                return kind if isinstance(kind, str) and kind else "FAILED"
        return None

    async def close(self) -> None:
        """Give the session back to the server, if one is open."""
        if self._open:
            self._open = False
            await _logout(self._session)
