"""Which regional server holds an account's Mi Fitness data.

Every region has its own server with its own data, and a read on the wrong one
succeeds with no rows. The Mi Fitness app does not derive the region from the
account: the user picks a country, the app looks its region up in the country table
and registers the account on that region's server. So an account can be registered in
more than one region, and no single server knows which one is in use.

``with_account_region`` finds the region of a fresh login. It asks each regional
server for the account's ``user_region``: a server the account is registered on
answers with its own ``region``, any other answers with advice only
(``advise_region``), which is not used. When that leaves more than one candidate, or
a server could not be asked, the region with the newest daily step row is taken. It
never falls back to a default: without a clear answer it raises ``RegionError``, and
the user names their country instead.
"""

from __future__ import annotations

import dataclasses
import time
from typing import Any

from mifit.auth.session import Session
from mifit.domains.base import as_int
from mifit.domains.daily_report import AGGREGATED_ENDPOINT
from mifit.errors import MiFitError, RegionError
from mifit.region import REGIONS, region_for_country_code
from mifit.transport import Transport

__all__ = ["require_region_for_country", "with_account_region"]

_USER_REGION_ENDPOINT = "region/user_region"
_USER_REGION_SIGN_PATH = "/region/user_region"
_HEALTHAPP_BASE_PATH = "healthapp/"
_TIMEOUT_S = 15.0
_DAY_S = 86400
# How far back a candidate region is searched for a daily step row.
_RECENT_DAYS = 92

_HOW_TO_CHOOSE = (
    "Name the country chosen in the Mi Fitness app when you log in, with its two-letter "
    "code: `mifit login --country GB`."
)


def require_region_for_country(country: str) -> str:
    """The region of a two-letter country code; ``ValueError`` for an unknown one."""
    region = region_for_country_code(country)
    if region is None:
        raise ValueError(
            f"unknown country code {country!r}; use a two-letter code such as GB, DE or US"
        )
    return region


def with_account_region(
    session: Session, http: Any = None, *, country: str | None = None
) -> Session:
    """``session`` with the region its account's data is in.

    ``country`` (a two-letter code) decides it without any request; an unknown code
    raises ``ValueError``. Otherwise the regional servers are asked, one at a time.
    Raises ``RegionError`` when their answers do not settle it.
    """
    if country is not None:
        region = require_region_for_country(country)
    else:
        region = _find_region(session, http)
    return dataclasses.replace(session, region=region)


def _find_region(session: Session, http: Any) -> str:
    registered: list[str] = []
    unanswered: list[str] = []
    for region in REGIONS:
        try:
            if _is_registered(_transport(session, region, http), region):
                registered.append(region)
        except (MiFitError, OSError):  # every ``requests`` error is an ``OSError``
            unanswered.append(region)

    if len(registered) == 1 and not unanswered:
        return registered[0]
    if not registered:
        if unanswered:
            raise RegionError(
                "Could not find out which Mi Fitness region this account is in: no answer "
                f"from {', '.join(unanswered)}. Try again later. {_HOW_TO_CHOOSE}"
            )
        raise RegionError(
            "This account is not registered in any Mi Fitness region. Check that it is the "
            f"account you use in the Mi Fitness app. {_HOW_TO_CHOOSE}"
        )

    newest = _newest_step_days(session, registered, http)
    if newest is not None:
        latest = max(newest.values(), default=0)
        with_latest = [region for region, day in newest.items() if day == latest]
        if len(with_latest) == 1:
            return with_latest[0]
    raise RegionError(
        "Could not tell which Mi Fitness region holds this account's data; it is "
        f"registered in: {', '.join(registered)}. {_HOW_TO_CHOOSE}"
    )


def _transport(session: Session, region: str, http: Any) -> Transport:
    # One request per server, so there is nothing to space out.
    return Transport(
        dataclasses.replace(session, region=region), http=http, delay_s=0, timeout_s=_TIMEOUT_S
    )


def _is_registered(transport: Transport, region: str) -> bool:
    payload = transport.get_json(
        _USER_REGION_ENDPOINT,
        None,
        sign_path=_USER_REGION_SIGN_PATH,
        base_path=_HEALTHAPP_BASE_PATH,
    )
    result = payload.get("result")
    return isinstance(result, dict) and result.get("region") == region


def _newest_step_days(
    session: Session, regions: list[str], http: Any
) -> dict[str, int] | None:
    """The day key of the newest recent daily step row in each region that has one;
    ``None`` when a region could not be read, which leaves the comparison open."""
    now = int(time.time())
    newest: dict[str, int] = {}
    for region in regions:
        try:
            payload = _transport(session, region, http).get_json(
                AGGREGATED_ENDPOINT,
                {
                    "tag": "daily_report",
                    "key": "steps",
                    "reverse": True,
                    "limit": 1,
                    "start_time": now - _RECENT_DAYS * _DAY_S,
                    "end_time": now + _DAY_S,
                },
            )
        except (MiFitError, OSError):
            return None
        result = payload.get("result")
        rows = result.get("data_list") if isinstance(result, dict) else None
        days = [
            day
            for row in (rows if isinstance(rows, list) else [])
            if isinstance(row, dict) and (day := as_int(row.get("time"))) is not None
        ]
        if days:
            newest[region] = max(days)
    return newest
