import pytest

from mifit.errors import MiFitError
from mifit.region import BASE_HOST, REGIONS, region_for_country_code, regionalize


def test_cn_host_unchanged():
    assert regionalize(BASE_HOST, "cn") == BASE_HOST


def test_non_cn_host_prefixed():
    assert regionalize(BASE_HOST, "de") == "https://de.hlth.io.mi.com/"


def test_country_code_maps():
    assert region_for_country_code("CN") == "cn"
    assert region_for_country_code("DE") == "de"
    assert region_for_country_code("US") == "us"
    assert region_for_country_code("SG") == "sg"
    assert region_for_country_code("IN") == "i2"
    assert region_for_country_code("RU") == "ru"


def test_unknown_country_code_returns_none():
    assert region_for_country_code("ZZ") is None


def test_uk_is_accepted_for_gb():
    assert region_for_country_code("uk") == region_for_country_code("GB") == "de"


def test_regions_are_the_servers_of_the_table():
    assert REGIONS == ("cn", "de", "i2", "ru", "sg", "us")


@pytest.mark.parametrize("region", ["", "xx", "DE"])
def test_a_region_there_is_not_is_refused(region):
    with pytest.raises(MiFitError, match="mifit login"):
        regionalize(BASE_HOST, region)
