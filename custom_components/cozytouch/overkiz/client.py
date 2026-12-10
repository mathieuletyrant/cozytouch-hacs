"""Atlantic's Overkiz server, read and never written.

One login, one read of the setup, one logout. See docs/decisions.md.
"""

from __future__ import annotations

from dataclasses import dataclass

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
