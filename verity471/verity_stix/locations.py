"""Map Verity471 countries, regions and sectors to STIX.

Countries and regions become ``Location`` objects and sectors become
``identity_class="class"`` Identities, named as in OpenCTI's reference datasets
(see ``reference_data``) so they merge with the ones customers already have
instead of duplicating them. A country carries its ISO 3166-1 codes: alpha-2 in
``country`` and both codes in ``x_opencti_aliases``, which OpenCTI's map uses.

They are shared reference data, so they carry no author, marking or label. The
same goes for the relationships between them (country ``located-at`` region,
sub-sector ``part-of`` sector).
"""
import logging
import re
from typing import List, Optional, Tuple, Union

import pycti
from stix2 import Identity, Location, Relationship

from .reference_data import COUNTRIES, SECTOR_PARENTS, SECTORS

log = logging.getLogger(__name__)

# Verity471 country spellings that differ from the OpenCTI names. Names that
# match an OpenCTI name (ignoring case) need no entry.
VERITY_COUNTRY_NAMES = {
    "Bolivia": "Bolivia (Plurinational State of)",
    "Bonaire, Sint Eustatius and Saba": "Bonaire",
    "Bosnia": "Bosnia and Herzegovina",
    "Congo (Brazzaville)": "Congo",
    "Congo, Democratic Republic of the": "Democratic Republic of the Congo",
    "Cote d'Ivoire (Ivory Coast)": "Côte d’Ivoire",
    "Curacao": "Curaçao",
    "Czech Republic": "Czechia",
    "Eswatini (ex-Swaziland)": "Eswatini",
    "Hong Kong": "Hong Kong Special Administrative Region",
    "Iran": "Iran (Islamic Republic of)",
    "Korea, North": "Democratic People's Republic of Korea",
    "Korea, South": "Republic of Korea",
    "Laos": "Lao People's Democratic Republic",
    "Macao": "Macao Special Administrative Region",
    "Moldova": "Republic of Moldova",
    "Myanmar (ex-Burma)": "Myanmar",
    "Palestinian territories": "State of Palestine",
    "Russia": "Russian Federation",
    "Saint Martin": "Saint Martin (French Part)",
    "Sint Maarten": "Sint Maarten (Dutch part)",
    "Sri Lanka (ex-Ceylon)": "Sri Lanka",
    "Syria": "Syrian Arab Republic",
    "Tanzania, United Republic of": "United Republic of Tanzania",
    "Timor Leste (West)": "Timor-Leste",
    "U.K.": "United Kingdom of Great Britain and Northern Ireland",
    "U.S.": "United States of America",
    "United Arab Emirates (UAE)": "United Arab Emirates",
    "United Kingdom": "United Kingdom of Great Britain and Northern Ireland",
    "United States": "United States of America",
    "Vatican City State (Holy See)": "Holy See",
    "Venezuela": "Venezuela (Bolivarian Republic of)",
    "Vietnam": "Viet Nam",
}

# Verity471 regions whose OpenCTI name differs. Verity471's "North America"
# (Bermuda, Canada, Greenland, U.S.) is exactly OpenCTI's "Northern America".
# Regions OpenCTI doesn't have (Central America, South America) keep their name.
VERITY_REGION_NAMES = {
    "North America": "Northern America",
    "The Caribbean": "Caribbean",
}

# Verity471 industry -> OpenCTI sector(s). The industry is more specific than the
# Verity471 sector above it, so it decides when it is known.
VERITY_INDUSTRY_SECTORS = {
    # Consumer and industrial products sector
    "Retail, wholesale and distribution industry": "Retail (distribution)",
    "Transportation industry": "Transport",
    "Hospitality industry": "Hospitality",
    "Consumer business industry": "Retail (distribution)",
    "Consumer products industry": "Manufacturing",
    "Sports and leisure industry": "Sports",
    "Aviation industry": "Air transport",
    "Transportation and logistics industry": "Logistics",
    "Restaurants and food service industry": "Food and drinks businesses",
    "Fashion industry": "Retail (distribution)",
    # Professional services and consulting sector
    "Financial and investment consulting industry": "Consulting",
    "Law services and consulting industry": "Legal consulting",
    "Information technology (IT) or technology consulting industry": "Information Technologies Consulting",
    "IT or technology consulting industry": "Information Technologies Consulting",
    "Management and operations consulting industry": "Consulting",
    "Marketing and sales consulting industry": "Consulting",
    "Human resources consulting industry": "Consulting",
    "Physical security consulting industry": "Consulting",
    "Political consulting industry": "Consulting",
    # Manufacturing sector
    "Industrial products and services industry": "Manufacturing",
    "Automotive industry": "Manufacturing",
    "Chemicals and specialty materials industry": "Heavy industries",
    "Aerospace and defense industry": "Defense industry",
    # Real estate sector (OpenCTI has no real estate sector; see VERITY_SECTORS)
    "Engineering and construction industry": "Construction",
    # Technology, media and telecommunications sector
    "Technology industry": "Technologies",
    "Telecommunications industry": "Telecommunications",
    "Media and entertainment industry": "Medias and audiovisual",
    "Cloud services industry": "Hosting service providers",
    "Gaming industry": "Entertainment industry",
    "Internet of Things (IoT) industry": "Technologies",
    # Public sector
    "Education": "Education",
    "National government": "Central administration and government",
    "Regional government": "Local administrations",
    "Public safety": "Government and administrations",
    "Military and defense": "Defense ministries (including the military)",
    "International government": "International organizations",
    "Intelligence agencies": "Government and administrations",
    "Paramilitary": "Defense",
    "Cyber governance organizations": "Government and administrations",
    # Life sciences and health care sector
    "Health care providers and services industry": "Healthcare services",
    "Health care equipment and technology": "Health",
    "Pharmaceuticals, biotechnology and life sciences industry": "Pharmacy and drugs manufacturing",
    # Energy, resources and agriculture sector
    "Agriculture and food and beverage production industry": "Agriculture and agribusiness",
    "Power and utilities industry": "Electricity",
    "Oil, gas and consumable fuels industry": ("Oil", "Gas"),
    "Renewable energy industry": "Renewable energies",
    "Maritime industry": "Maritime transport",
    "Water industry": "Water distribution and supply",
    "Shipping and ports industry": "Maritime transport",
    "Mining industry": "Mining",
    # Financial services sector
    "Insurance industry": "Insurance services",
    "Health insurance providers": "Insurance services",
    "Life insurance providers": "Insurance services",
    "Property insurance providers": "Insurance services",
    "Auto insurance providers": "Insurance services",
    "Banking and securities industry": "Banking institutions",
    "Investment management industry": "Financial organizations",
    "Payment processing industry": "Financial organizations",
    # Nonprofit sector
    "Nongovernmental organizations (NGOs)": "Non-Governmental Organizations (NGOs)",
    "Operational NGOs": "Non-Governmental Organizations (NGOs)",
    "Advocacy NGOs": "Non-Governmental Organizations (NGOs)",
    "Charitable organizations": "Non-Governmental Organizations (NGOs)",
    "Private charitable foundations": "Non-Governmental Organizations (NGOs)",
    "Civic leagues and social welfare organizations": "Civil society",
    "Social advocacy groups": "Civil society",
    # Research and development sector
    "Scientific research and development organizations": "Research",
    "Multipurpose research institutes": "Research",
    # Automation sector
    "Industrial automation industry": "Manufacturing",
    "Supervisory control and data acquisition (SCADA) and industrial control systems (ICSs)": "Manufacturing",
    # Digital currency sector
    "Cryptocurrency industry": "Financial organizations",
}

# Verity471 sector -> OpenCTI sector, used when the industry is missing or not in
# the table above. ``None`` means no OpenCTI sector fits the whole Verity471
# sector, so it is emitted under its own name without the " sector" suffix
# (e.g. "Real estate").
VERITY_SECTORS = {
    "Consumer and industrial products sector": None,
    "Professional services and consulting sector": "Consulting",
    "Manufacturing sector": "Manufacturing",
    "Real estate sector": None,
    "Technology, media and telecommunications sector": None,
    "Public sector": "Government and administrations",
    "Life sciences and health care sector": "Health",
    "Energy, resources and agriculture sector": None,
    "Financial services sector": "Finance",
    "Nonprofit sector": "Civil society",
    "Diversified business sector": None,
    "Research and development sector": "Research",
    "Automation sector": "Manufacturing",
    "Digital currency sector": "Finance",
}


def _key(name: str) -> str:
    """Comparison key: case-insensitive, straight apostrophes, single spaces."""
    return re.sub(r"\s+", " ", name.replace("’", "'")).strip().casefold()


_COUNTRIES_BY_KEY = {_key(name): name for name in COUNTRIES}
_COUNTRIES_BY_KEY.update({_key(k): v for k, v in VERITY_COUNTRY_NAMES.items()})
# Verity471 spellings kept as extra aliases on the country, so they can be searched.
_VERITY_COUNTRY_ALIASES = {}
for _verity_name, _name in VERITY_COUNTRY_NAMES.items():
    _VERITY_COUNTRY_ALIASES.setdefault(_name, []).append(_verity_name)
_COUNTRIES_BY_CODE = {code: name for name, codes in COUNTRIES.items() for code in codes}
_REGIONS_BY_KEY = {_key(k): v for k, v in VERITY_REGION_NAMES.items()}
_INDUSTRIES_BY_KEY = {_key(k): v for k, v in VERITY_INDUSTRY_SECTORS.items()}
_SECTORS_BY_KEY = {_key(k): (k, v) for k, v in VERITY_SECTORS.items()}


def map_country(name: Optional[str], iso: Optional[str] = None) -> Optional[Location]:
    """Map a Verity471 country name to a Country ``Location``, or ``None`` if empty.

    ``iso``, an ISO 3166-1 alpha-2 or alpha-3 code, is used when the name is missing
    or not known. A name with no known ISO code is still mapped, under its own name.
    """
    canonical = _COUNTRIES_BY_KEY.get(_key(name)) if name and name.strip() else None
    if not canonical and iso:
        canonical = _COUNTRIES_BY_CODE.get(iso.strip().upper())
    if not canonical:
        if not name or not name.strip():
            return None
        log.debug("No ISO code known for country %r", name)
        canonical = name.strip()
    properties = {"x_opencti_location_type": "Country"}
    country = canonical
    if codes := COUNTRIES.get(canonical):
        alpha2, alpha3 = codes
        country = alpha2
        properties["x_opencti_aliases"] = [alpha3, alpha2] + _VERITY_COUNTRY_ALIASES.get(canonical, [])
    return Location(
        id=pycti.Location.generate_id(canonical, "Country"),
        name=canonical,
        country=country,
        custom_properties=properties,
    )


def map_region(name: Optional[str]) -> Optional[Location]:
    """Map a Verity471 region name to a Region ``Location``, or ``None`` if empty."""
    if not name or not name.strip():
        return None
    canonical = _REGIONS_BY_KEY.get(_key(name)) or name.strip()
    return Location(
        id=pycti.Location.generate_id(canonical, "Region"),
        name=canonical,
        # STIX region-ov style value, e.g. "northern-america"
        region=re.sub(r"[^a-z0-9]+", "-", canonical.lower()).strip("-"),
        custom_properties={"x_opencti_location_type": "Region"},
    )


def sector_names(sector: Optional[str], industry: Optional[str]) -> List[str]:
    """OpenCTI sector names for a Verity471 sector / industry pair."""
    mapped: Union[str, Tuple[str, ...], None] = None
    if industry and industry.strip():
        mapped = _INDUSTRIES_BY_KEY.get(_key(industry))
    if not mapped and sector and sector.strip():
        verity_sector, mapped = _SECTORS_BY_KEY.get(_key(sector), (sector.strip(), None))
        if not mapped:
            mapped = re.sub(r"\s+sector$", "", verity_sector.strip(), flags=re.IGNORECASE)
    if not mapped:
        return []
    return list(mapped) if isinstance(mapped, tuple) else [mapped]


def map_sector(name: str) -> Identity:
    return Identity(
        id=pycti.Identity.generate_id(name, identity_class="class"),
        name=name,
        identity_class="class",
    )


def reference_relationship(source_ref: str, target_ref: str, relationship_type: str) -> Relationship:
    """A relationship between two pieces of reference data: no author, marking or label."""
    return Relationship(
        id=pycti.StixCoreRelationship.generate_id(relationship_type, source_ref, target_ref),
        relationship_type=relationship_type,
        source_ref=source_ref,
        target_ref=target_ref,
    )


def map_sector_with_parent(name: str) -> List[Union[Identity, Relationship]]:
    """The sector, plus its parent sector and the ``part-of`` link when it is a sub-sector."""
    sector = map_sector(name)
    objects: List[Union[Identity, Relationship]] = [sector]
    if parent_name := SECTOR_PARENTS.get(name):
        parent = map_sector(parent_name)
        objects.extend([parent, reference_relationship(sector.id, parent.id, "part-of")])
    elif name not in SECTORS:
        log.debug("Sector %r is not in OpenCTI's taxonomy", name)
    return objects
