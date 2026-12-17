"""``mifit.auth.account_region``: finding the region an account's data is in.

``Servers`` stands for the regional servers, keyed by region: a real ``Transport``
signs and decrypts, only the HTTP client is a fake. Every value is synthetic.
"""

import dataclasses
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest
import requests

from mifit.auth.account_region import with_account_region
from mifit.errors import MiFitError, RegionError
from mifit.region import REGIONS
from support import SYNTH_SSECURITY, _encrypt_body, synthetic_session

LOGIN = dataclasses.replace(synthetic_session(), region="")
DAY = 86400


class Servers:
    """``registered``: the regions the account is registered in. ``newest``: the day
    key of each region's newest step row. ``down`` / ``steps_down``: the regions whose
    lookup / step read fails."""

    def __init__(self, registered=(), *, newest=None, down=(), steps_down=()):
        self.registered = registered
        self.newest = newest or {}
        self.down = down
        self.steps_down = steps_down
        self.lookups = []
        self.step_reads = []

    def get(self, url, *, params, headers, timeout):
        parts = urlparse(url)
        region = headers["region_tag"]
        prefix = "" if region == "cn" else f"{region}."
        assert parts.hostname == f"{prefix}hlth.io.mi.com"
        if parts.path == "/healthapp/region/user_region":
            self.lookups.append(region)
            if region in self.down:
                raise requests.ConnectionError("synthetic: no route")
            if region in self.registered:
                result = {"country": "XX", "region": region}
            else:  # advice points at China whatever the account is
                result = {"advise_country": "CN", "advise_region": "cn"}
        else:
            assert parts.path.endswith("/get_aggregated_fitness_data_by_time")
            self.step_reads.append(region)
            if region in self.steps_down:
                return SimpleNamespace(status_code=500, text="")
            rows = [{"time": self.newest[region]}] if region in self.newest else []
            result = {"data_list": rows, "has_more": False}
        body = _encrypt_body({"code": 0, "result": result}, params["_nonce"], SYNTH_SSECURITY)
        return SimpleNamespace(status_code=200, text=body)


@pytest.mark.parametrize("region", REGIONS)
def test_the_region_is_where_the_account_is_registered(region):
    servers = Servers([region])

    session = with_account_region(LOGIN, servers)

    assert session == dataclasses.replace(LOGIN, region=region)
    assert sorted(servers.lookups) == sorted(REGIONS)
    assert servers.step_reads == []


def test_advice_from_the_china_server_does_not_make_a_uk_account_chinese():
    assert with_account_region(LOGIN, Servers(["de"])).region == "de"


def test_of_two_registrations_the_one_with_data_wins():
    servers = Servers(["cn", "us"], newest={"cn": 100 * DAY})

    assert with_account_region(LOGIN, servers).region == "cn"
    assert sorted(servers.step_reads) == ["cn", "us"]


def test_of_two_regions_with_data_the_newest_wins():
    servers = Servers(["cn", "de"], newest={"cn": 100 * DAY, "de": 130 * DAY})

    assert with_account_region(LOGIN, servers).region == "de"


@pytest.mark.parametrize("newest", [{}, {"cn": 100 * DAY, "us": 100 * DAY}])
def test_two_registrations_that_data_cannot_tell_apart_are_not_guessed(newest):
    with pytest.raises(RegionError) as excinfo:
        with_account_region(LOGIN, Servers(["cn", "us"], newest=newest))

    assert "registered in: cn, us" in str(excinfo.value)
    assert "mifit login --country GB" in str(excinfo.value)


def test_a_failed_step_read_leaves_two_registrations_undecided():
    servers = Servers(["cn", "us"], newest={"cn": 100 * DAY}, steps_down=["us"])

    with pytest.raises(RegionError):
        with_account_region(LOGIN, servers)


def test_an_unreachable_server_does_not_stop_a_region_with_data():
    servers = Servers(["de"], newest={"de": 100 * DAY}, down=["ru"])

    assert with_account_region(LOGIN, servers).region == "de"


def test_an_unreachable_server_could_be_the_right_one_when_the_other_is_empty():
    with pytest.raises(RegionError):
        with_account_region(LOGIN, Servers(["cn", "de"], down=["de"]))


def test_no_registration_names_the_country_option():
    with pytest.raises(RegionError, match="not registered in any") as excinfo:
        with_account_region(LOGIN, Servers())

    assert "mifit login --country GB" in str(excinfo.value)


def test_no_answer_at_all_is_not_taken_for_no_registration():
    with pytest.raises(RegionError, match="no answer from") as excinfo:
        with_account_region(LOGIN, Servers(down=REGIONS))

    assert isinstance(excinfo.value, MiFitError)
    assert LOGIN.service_token not in str(excinfo.value)


@pytest.mark.parametrize("country, region", [("GB", "de"), ("uk", "de"), ("CN", "cn")])
def test_a_named_country_decides_without_a_request(country, region):
    servers = Servers(["us"])

    assert with_account_region(LOGIN, servers, country=country).region == region
    assert servers.lookups == []


@pytest.mark.parametrize("country", ["ZZ", ""])
def test_an_unknown_country_is_refused(country):
    with pytest.raises(ValueError, match="unknown country code"):
        with_account_region(LOGIN, Servers(["cn"]), country=country)
