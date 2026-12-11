import json

import pycti
import pytest

from verity471.verity_stix import STIXMapperSettings
from verity471.verity_stix.locations import (VERITY_COUNTRY_NAMES, VERITY_INDUSTRY_SECTORS, VERITY_REGION_NAMES,
                                             VERITY_SECTORS, map_country, map_region, map_sector_with_parent,
                                             sector_names)
from verity471.verity_stix.mappers.reports import ReportMapper
from verity471.verity_stix.reference_data import COUNTRIES, SECTOR_PARENTS, SECTORS


def test_verity_country_names_map_to_known_countries():
    assert set(VERITY_COUNTRY_NAMES.values()) <= set(COUNTRIES)


def test_verity_sectors_map_to_opencti_taxonomy():
    targets = set()
    for value in list(VERITY_INDUSTRY_SECTORS.values()) + [v for v in VERITY_SECTORS.values() if v]:
        targets.update(value if isinstance(value, tuple) else [value])
    assert targets <= SECTORS


def test_reference_data_is_consistent():
    assert set(SECTOR_PARENTS) | set(SECTOR_PARENTS.values()) <= SECTORS
    assert all(len(a2) == 2 and len(a3) == 3 for a2, a3 in COUNTRIES.values())
    assert len({a3 for _, a3 in COUNTRIES.values()}) == len(COUNTRIES)
    assert not set(VERITY_REGION_NAMES.values()) & set(VERITY_REGION_NAMES)


@pytest.mark.parametrize("verity_name, name, alpha2, alpha3", [
    ("United States", "United States of America", "US", "USA"),
    ("U.S.", "United States of America", "US", "USA"),
    ("Korea, South", "Republic of Korea", "KR", "KOR"),
    ("Cote d’Ivoire (Ivory Coast)", "Côte d’Ivoire", "CI", "CIV"),
    ("Cote d'Ivoire (Ivory Coast)", "Côte d’Ivoire", "CI", "CIV"),
    ("germany", "Germany", "DE", "DEU"),
    (" Taiwan ", "Taiwan", "TW", "TWN"),
    ("Kosovo", "Kosovo", "XK", "XKX"),
])
def test_map_country(verity_name, name, alpha2, alpha3):
    country = map_country(verity_name)
    assert country.name == name
    assert country.country == alpha2
    assert country.x_opencti_location_type == "Country"
    assert country.x_opencti_aliases[:2] == [alpha3, alpha2]
    # Same ID as the country in OpenCTI's dataset, so the two merge.
    assert country.id == pycti.Location.generate_id(name, "Country")
    assert not hasattr(country, "created_by_ref") and not hasattr(country, "object_marking_refs")


def test_map_country_keeps_verity_spellings_as_aliases():
    assert map_country("United Kingdom").x_opencti_aliases == ["GBR", "GB", "U.K.", "United Kingdom"]
    assert map_country("Germany").x_opencti_aliases == ["DEU", "DE"]


def test_map_country_unknown_name():
    country = map_country("Atlantis")
    assert country.name == "Atlantis"
    assert country.country == "Atlantis"
    assert not hasattr(country, "x_opencti_aliases")


@pytest.mark.parametrize("value", [None, "", "  "])
def test_map_country_and_region_empty(value):
    assert map_country(value) is None
    assert map_region(value) is None


@pytest.mark.parametrize("verity_name, name, region", [
    ("North America", "Northern America", "northern-america"),
    ("The Caribbean", "Caribbean", "caribbean"),
    ("Middle East", "Middle East", "middle-east"),
    ("Central America", "Central America", "central-america"),
])
def test_map_region(verity_name, name, region):
    location = map_region(verity_name)
    assert (location.name, location.region, location.x_opencti_location_type) == (name, region, "Region")
    assert location.id == pycti.Location.generate_id(name, "Region")


@pytest.mark.parametrize("sector, industry, expected", [
    ("Financial services sector", "Banking and securities industry", ["Banking institutions"]),
    # The industry decides; the sector is the fallback.
    ("Financial services sector", "Something new industry", ["Finance"]),
    ("Financial services sector", None, ["Finance"]),
    (None, "Mining industry", ["Mining"]),
    ("Energy, resources and agriculture sector", "Oil, gas and consumable fuels industry", ["Oil", "Gas"]),
    # No OpenCTI sector fits: the Verity471 sector keeps its name.
    ("Real estate sector", "Real estate fund and investor industry", ["Real estate"]),
    ("Brand new sector", None, ["Brand new"]),
    (None, None, []),
    ("", "", []),
])
def test_sector_names(sector, industry, expected):
    assert sector_names(sector, industry) == expected


def test_map_sector_with_parent():
    sector, parent, part_of = map_sector_with_parent("Banking institutions")
    assert (sector.name, sector.identity_class) == ("Banking institutions", "class")
    assert sector.id == pycti.Identity.generate_id("Banking institutions", identity_class="class")
    assert parent.name == "Finance"
    assert (part_of.relationship_type, part_of.source_ref, part_of.target_ref) == ("part-of", sector.id, parent.id)
    assert not hasattr(part_of, "created_by_ref") and not hasattr(part_of, "object_marking_refs")
    assert [o.name for o in map_sector_with_parent("Finance")] == ["Finance"]
    assert [o.name for o in map_sector_with_parent("Real estate")] == ["Real estate"]


def _breach_alert(**victim):
    return {
        "id": "report--00000000-713f-5f41-9ee4-45b3ff027017",
        "type": "breach_alert",
        "title": "Breach",
        "creation_ts": "2026-01-06T11:00:00Z",
        "body": "Body",
        "victims": [{"name": "Acme Corp.", **victim}],
    }


def _map(source, **settings) -> dict:
    bundle = ReportMapper(STIXMapperSettings(report_full_content=False, **settings)).map(source)
    return json.loads(bundle.serialize())["objects"]


def _relationships(objects):
    names = {o["id"]: o.get("name") for o in objects}
    return sorted((names[o["source_ref"]], o["relationship_type"], names[o["target_ref"]])
                  for o in objects if o["type"] == "relationship")


def test_report_victim_locations_and_sectors():
    objects = _map(_breach_alert(country="Russia", region="Europe", industries=[
        {"industry": "Law services and consulting industry", "sector": "Professional services and consulting sector"},
        {"industry": "Conglomerates", "sector": "Diversified business sector"},
    ]))
    assert _relationships(objects) == [
        ("Acme Corp.", "located-at", "Russian Federation"),
        ("Acme Corp.", "part-of", "Diversified business"),
        ("Acme Corp.", "part-of", "Legal consulting"),
        ("Legal consulting", "part-of", "Consulting"),
        ("Russian Federation", "located-at", "Europe"),
    ]
    report = next(o for o in objects if o["type"] == "report")
    assert set(report["object_refs"]) == {o["id"] for o in objects if o["type"] in ("identity", "location", "relationship")
                                         and o["id"] != report["created_by_ref"]}


def test_report_victim_without_country_or_sector():
    objects = _map(_breach_alert(region="Europe"))
    assert [o["name"] for o in objects if o["type"] == "location"] == ["Europe"]
    assert _relationships(objects) == []


def test_report_locations_are_listed_without_relationships_to_actors():
    source = {
        "id": "report--00000000-6922-5645-af58-aa977f4b8ead",
        "type": "info_report",
        "title": "Info",
        "creation_ts": "2026-01-06T11:00:00Z",
        "actor_subject_of_report": [{"handle": "someactor"}],
        "locations": [
            {"country": "Iran", "region": "Middle East", "link": "originated from"},
            {"country": "Iran", "region": "Middle East", "link": "impacts"},
            {"country": "Israel", "region": "Middle East", "link": "active"},
            {"region": "European Union", "link": "impacts"},
        ],
    }
    objects = _map(source)
    assert sorted(o["name"] for o in objects if o["type"] == "location") == [
        "European Union", "Iran (Islamic Republic of)", "Israel", "Middle East"]
    assert _relationships(objects) == [
        ("Iran (Islamic Republic of)", "located-at", "Middle East"),
        ("Israel", "located-at", "Middle East"),
    ]


def test_report_locations_and_sectors_can_be_turned_off():
    source = _breach_alert(country="Russia", region="Europe",
                           industries=[{"industry": "Mining industry", "sector": "Energy, resources and agriculture sector"}])
    source["locations"] = [{"country": "France", "region": "Europe"}]
    objects = _map(source, map_locations_and_sectors=False)
    assert not [o for o in objects if o["type"] in ("location", "relationship")]
    assert [o["name"] for o in objects if o["type"] == "identity" and o.get("identity_class") == "class"] == []


def _targets(objects):
    return [r for r in _relationships(objects) if r[1] == "targets"]


def test_breach_alert_actor_targets_victim_country_and_sector():
    source = _breach_alert(country="Russia", region="Europe", industries=[
        {"industry": "Law services and consulting industry", "sector": "Professional services and consulting sector"}])
    source.update(actor_or_group="SomeGroup", entities=[{"type": "Handle", "value": "somegroup"}])
    objects = _map(source)
    # The Handle entity is reused for the actor (names compared case-insensitively)
    assert [o["name"] for o in objects if o["type"] == "threat-actor"] == ["somegroup"]
    # Not the region, nor the parent sector
    assert _targets(objects) == [
        ("somegroup", "targets", "Acme Corp."),
        ("somegroup", "targets", "Legal consulting"),
        ("somegroup", "targets", "Russian Federation"),
    ]
    targets = {next(n["name"] for n in objects if n["id"] == o["target_ref"]): o
               for o in objects if o.get("relationship_type") == "targets"}
    # Only the edge to the victim is dated, so the others merge across alerts in OpenCTI
    assert targets["Acme Corp."]["start_time"] == "2026-01-06T11:00:00Z"
    assert targets["Acme Corp."]["id"] == pycti.StixCoreRelationship.generate_id(
        "targets", targets["Acme Corp."]["source_ref"], targets["Acme Corp."]["target_ref"],
        start_time="2026-01-06T11:00:00.000Z")
    assert "start_time" not in targets["Russian Federation"] and "start_time" not in targets["Legal consulting"]
    assert all(o["created_by_ref"] and o["object_marking_refs"] for o in targets.values())
    report = next(o for o in objects if o["type"] == "report")
    assert {o["id"] for o in targets.values()} <= set(report["object_refs"])


def test_breach_alert_actor_not_in_entities_is_mapped_from_actor_or_group():
    source = _breach_alert(country="Russia")
    source.update(actor_or_group="SomeGroup", entities=[{"type": "Handle", "value": "otheractor"}])
    objects = _map(source)
    assert sorted(o["name"] for o in objects if o["type"] == "threat-actor") == ["SomeGroup", "otheractor"]
    assert _targets(objects) == [("SomeGroup", "targets", "Acme Corp."),
                                 ("SomeGroup", "targets", "Russian Federation")]


def test_breach_alert_without_locations_and_sectors_targets_only_victim():
    source = _breach_alert(country="Russia", industries=[{"industry": "Mining industry"}])
    source["actor_or_group"] = "SomeGroup"
    assert _targets(_map(source, map_locations_and_sectors=False)) == [("SomeGroup", "targets", "Acme Corp.")]


def test_breach_alert_without_actor_has_no_targets():
    assert _targets(_map(_breach_alert(country="Russia"))) == []


def test_breach_alert_with_unmappable_actor_has_no_targets():
    # A one-character name maps to no ThreatActor: the report is still mapped
    source = _breach_alert(country="Russia")
    source["actor_or_group"] = "X"
    objects = _map(source)
    assert [o for o in objects if o["type"] == "report"]
    assert _targets(objects) == []


def test_other_reports_have_no_targets():
    source = _breach_alert(country="Russia", industries=[{"industry": "Mining industry"}])
    source.update(id="report--00000000-1111-5f41-9ee4-45b3ff027017", type="fintel",
                  actor_or_group="SomeGroup", entities=[{"type": "Handle", "value": "SomeGroup"}])
    objects = _map(source)
    assert [o["name"] for o in objects if o["type"] == "identity" and o.get("identity_class") == "organization"
            and o["name"] == "Acme Corp."]
    assert _targets(objects) == []


def test_geopol_report_victims_are_mapped():
    source = _breach_alert(country="Poland", industries=[{"industry": "Banking and securities industry"}])
    source.update(id="report--00000000-2222-5f41-9ee4-45b3ff027017", type="geopol_report")
    objects = _map(source)
    assert _relationships(objects) == [
        ("Acme Corp.", "located-at", "Poland"),
        ("Acme Corp.", "part-of", "Banking institutions"),
        ("Banking institutions", "part-of", "Finance"),
    ]


@pytest.mark.parametrize("country, iso, expected", [
    pytest.param(None, "PL", "Poland", id="iso-only"),
    pytest.param(None, "pol", "Poland", id="alpha-3-lowercase"),
    pytest.param("Polska", "PL", "Poland", id="unknown-name"),
    pytest.param("Germany", "PL", "Germany", id="name-wins"),
    pytest.param("Polska", "ZZ", "Polska", id="unknown-both"),
])
def test_report_location_country_from_iso(country, iso, expected):
    source = {
        "id": "report--00000000-3333-5f41-9ee4-45b3ff027017",
        "type": "fintel",
        "title": "Fintel",
        "creation_ts": "2026-01-06T11:00:00Z",
        "locations": [{"country": country, "iso": iso, "region": "Europe"}],
    }
    objects = _map(source)
    assert sorted(o["name"] for o in objects if o["type"] == "location") == sorted([expected, "Europe"])


def test_report_location_without_country_or_known_iso_has_only_region():
    source = {
        "id": "report--00000000-3333-5f41-9ee4-45b3ff027017",
        "type": "fintel",
        "title": "Fintel",
        "creation_ts": "2026-01-06T11:00:00Z",
        "locations": [{"iso": "ZZ", "region": "Europe"}],
    }
    assert [o["name"] for o in _map(source) if o["type"] == "location"] == ["Europe"]
