"""One polite way to talk to the outside world.

Every live API call in this project goes through here, so that three things
are true everywhere rather than in some files and not others:

  1. We identify ourselves with a User-Agent. Public APIs like being able to
     see who is calling them, and some will refuse an anonymous client.
  2. We pause briefly between calls. These services are free, run by public
     research institutes, and shared with everyone else in the world.
  3. We retry a failure that is probably temporary, instead of crashing a
     twenty-minute pipeline run because one request timed out.

Nothing in here is clever. That is the point: the interesting code should be
about biology, not about HTTP.
"""

from __future__ import annotations

import time

import requests

from src.config import API_PAUSE_SECONDS, USER_AGENT

# Errors worth trying again: the server is busy or briefly unavailable, not
# "you asked for something that does not exist".
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

_session: requests.Session | None = None


def session() -> requests.Session:
    """A single reused connection, which is faster than opening a new one."""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": USER_AGENT})
    return _session


def request(method: str, url: str, *, attempts: int = 3, **kwargs) -> requests.Response:
    """Make one HTTP request, retrying the failures that are worth retrying.

    Raises the underlying error if every attempt fails, so a real problem is
    still loud. It is never silent about a failure.
    """
    kwargs.setdefault("timeout", 60)
    last_error: Exception | None = None

    for attempt in range(1, attempts + 1):
        time.sleep(API_PAUSE_SECONDS)
        try:
            response = session().request(method, url, **kwargs)
            if response.status_code in RETRYABLE_STATUS and attempt < attempts:
                # Wait longer each time: 1s, then 2s, then 4s.
                time.sleep(2 ** (attempt - 1))
                continue
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            last_error = error
            if attempt == attempts:
                break
            time.sleep(2 ** (attempt - 1))

    raise RuntimeError(f"{method} {url} failed after {attempts} attempts") from last_error


def get(url: str, **kwargs) -> requests.Response:
    return request("GET", url, **kwargs)


def post(url: str, **kwargs) -> requests.Response:
    return request("POST", url, **kwargs)
