import datetime
from typing import Union, NamedTuple, Optional, List

from stix2 import Identity
import pycti

from verity471.verity_stix.constants import INTEL_471


class STIXMapperSettings(NamedTuple):
    client: Union['verity471', None] = None
    api_client: Union['ApiClient', None] = None
    # Get the full report content, including inline images, using an additional API call.
    # Only applies if the report returned by the search endpoint is truncated or has inline images.
    report_full_content: bool = True
    ioc_opencti_score: Optional[int] = None
    # When mapping alerts, wrap each alert's resolved target in an Incident
    # (incident_type "alert"/"data-breach") linked to the content graph. When
    # False, only the target content is emitted, tagged with watcher labels.
    alerts_create_incident: bool = True
    # Write the cleartext password (as returned by the API) to the UserAccount
    # ``credential`` field. Set False to emit the account without it; the
    # password strength is still noted in the description.
    credentials_include_plain_password: bool = True
    # Cache for parent objects fetched while mapping (e.g. a product's marketplace,
    # a resource's bot product), keyed internally by mapper. Leave as None: mappers
    # that fetch create one per run, and AlertsMapper shares one across all targets
    # of a page so each parent is fetched only once.
    lookup_cache: Optional[dict] = None
    # New fields go last, so that positional arguments keep their meaning.
    # Map report victims' countries, regions and sectors, and report locations,
    # to Location and sector Identity objects (named as in OpenCTI's reference
    # datasets, countries with ISO codes), with victim `located-at` country and
    # `part-of` sector relationships. Set False to leave them out.
    map_locations_and_sectors: bool = True
    # Leave out indicators whose `expiration_ts` has passed. Meant for an initial
    # backfill, where they would only be created already expired. Keep it off for
    # incremental runs: updates and revocations of indicators a consumer already
    # holds can arrive after their expiry and must get through.
    skip_expired_indicators: bool = False


class StixObjects:
    """
    Helper class for collecting unique STIX instances (by STIX ID)
    """
    def __init__(self, objects: Union[List, None]=None):
        self._container = {}
        if objects:
            self.extend(objects)

    def add(self, item):
        item_id = item.id
        if item_id not in self._container:
            self._container[item_id] = item

    def extend(self, __iterable):
        for i in __iterable:
            self.add(i)

    def get(self):
        return self._container.values()

    def __bool__(self):
        return bool(self._container)


author_name = f"{INTEL_471} Inc."
author_identity = Identity(
    id=pycti.Identity.generate_id(author_name, identity_class="organization"),
    name=author_name,
    identity_class="organization",
    created=datetime.datetime(2022, 1, 1),
    modified=datetime.datetime(2022, 1, 1),
)
