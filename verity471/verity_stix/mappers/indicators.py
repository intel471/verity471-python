import datetime
import logging
import pycti
from pydantic import TypeAdapter, ValidationError
from stix2.exceptions import InvalidValueError
from stix2 import Indicator, Bundle, Relationship, KillChainPhase


from .. import author_identity, StixObjects
from .common import StixMapper, BaseMapper, MappingConfig
from ..constants import MARKING, PLATFORM_VERITY471
from ..sco import map_domain, map_url, map_ipv4, map_file, map_email_address
from ..sdo import map_malware, map_infrastructure


log = logging.getLogger(__name__)
_DATETIME = TypeAdapter(datetime.datetime)


def _parse_datetime(value, item: dict):
    """
    An API timestamp (a datetime, or an ISO 8601 string as in a raw API dict) as an
    aware datetime; one without a UTC offset is taken as UTC. ``None`` if empty or
    unreadable. Uses the parser of the SDK models, so raw dicts and models agree.
    """
    if not value:
        return None
    try:
        parsed = _DATETIME.validate_python(value)
    except ValidationError:
        log.warning("Can't read timestamp %r of indicator %s", value, item.get("id"))
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=datetime.timezone.utc)


@StixMapper.register(
    "indicators", lambda x: "indicators" in x and isinstance(x["indicators"], list)
)
@StixMapper.register(
    "indicator",
    lambda x: isinstance(x, dict)
    and (x.get("id") or "").startswith(("malware-indicator--", "bph-indicator--")),
)
class IndicatorsMapper(BaseMapper):

    mapping_configs = {
        "url": MappingConfig(
            entities_mapper=map_url,
            kwargs_extractor=lambda i: {"value": i["data"]["url"]},
            name_extractor=lambda i: i["data"]["url"],
            opencti_type="Url"
        ),
        "ipv4": MappingConfig(
            entities_mapper=map_ipv4,
            kwargs_extractor=lambda i: {
                "value": i["data"]["ipv4"]["ip_address"]
            },
            name_extractor=lambda i: i["data"]["ipv4"]["ip_address"],
            opencti_type="IPv4-Addr"
        ),
        "file": MappingConfig(
            entities_mapper=map_file,
            kwargs_extractor=lambda i: {
                "md5": i["data"]["file"]["md5"],
                "sha1": i["data"]["file"]["sha1"],
                "sha256": i["data"]["file"]["sha256"],
            },
            name_extractor=lambda i: i["data"]["file"]["sha256"],
            opencti_type="StixFile"
        ),
        "domain": MappingConfig(
            entities_mapper=map_domain,
            kwargs_extractor=lambda i: {
                "value": i["data"]["domain"]
            },
            name_extractor=lambda i: i["data"]["domain"],
            opencti_type="Domain-Name"
        ),
        "email": MappingConfig(
            entities_mapper=map_email_address,
            kwargs_extractor=lambda i: {
                "value": i["data"]["email"]
            },
            name_extractor=lambda i: i["data"]["email"],
            opencti_type="Email-Addr"
        ),
       "yara": MappingConfig(
            entities_mapper=lambda value=None: None,
            kwargs_extractor=lambda i: {"value": None},
            name_extractor=lambda i: None,
            opencti_type=None
        )
    }

    def map(self, source: dict) -> Bundle:
        container = StixObjects()
        items = (
            source.get("indicators") or []
            if "count" in source
            else [source]
        )
        now = datetime.datetime.now(datetime.timezone.utc)
        if self.settings.skip_expired_indicators:
            kept = [i for i in items if not self._is_expired(i, now)]
            if skipped := len(items) - len(kept):
                log.info("Skipped %d of %d indicators as expired", skipped, len(items))
            items = kept
        # Records with the same pattern map to one STIX Indicator. If any of them is
        # active, revoked ones are left out, so the result doesn't depend on their order.
        active_patterns = {i.get("pattern") for i in items if not self._is_revoked(i)}
        for item in items:
            if self._is_revoked(item) and item.get("pattern") in active_patterns:
                log.debug("Skipping revoked indicator %s: an active one has the same pattern", item.get("id"))
                continue
            mapping_config = self.mapping_configs.get(item["type"])
            if not mapping_config:
                continue
            threat_data = item["threat"]["data"]
            if "malware_family" in threat_data:
                name = threat_data["malware_family"]["name"]
                threat_object = map_malware(name)
            elif "bulletproof_hosting" in threat_data:
                name = threat_data["bulletproof_hosting"]["provider"]
                threat_object = map_infrastructure(name)
            else:
                log.warning("Unknown threat data for indicator %s", item.get("id"))
                continue
            labels = [name, PLATFORM_VERITY471]
            try:
                labels.extend(self.get_girs_labels(item["classification"]["girs"]))
            except KeyError:
                pass
            custom_properties = {"x_opencti_main_observable_type": mapping_config.opencti_type}
            try:
                pattern = item["pattern"]
            except KeyError:
                log.warning("Can't get pattern for indicator %s", item.get("id"))
                continue
            if self.settings.ioc_opencti_score:
                custom_properties["x_opencti_score"] = self.settings.ioc_opencti_score
            
            indicator_kwargs = {
                "pattern_type": item["pattern_type"],
                "id": pycti.Indicator.generate_id(pattern),
                "pattern": pattern,
                "pattern_version": item["pattern_version"],
                "indicator_types": ["malicious-activity"],
                # An unreadable value is passed on as is, for stix2 to reject the indicator
                "valid_from": (_parse_datetime(item["activity"]["first_seen_ts"], item)
                               or item["activity"]["first_seen_ts"]),
                "valid_until": _parse_datetime(item.get("expiration_ts"), item) or item.get("expiration_ts"),
                "created_by_ref": author_identity,
                "object_marking_refs": [MARKING],
                "name": mapping_config.name_extractor(item),
                "description": item.get("description"),
                "labels": labels,
                "confidence": item["confidence"],
                "custom_properties": custom_properties
            }
            # Only `True` is sent: `revoked` defaults to false and stix2 leaves defaults out.
            # OpenCTI ignores `revoked` itself: it derives it from `valid_until` on create and
            # keeps it on upsert unless the score changes. Without `valid_until` it expires the
            # indicator a second after `valid_from`, and score 0 makes the upsert apply that.
            if self._is_revoked(item):
                indicator_kwargs["revoked"] = True
                indicator_kwargs.pop("valid_until")
                custom_properties["x_opencti_score"] = 0
            if kill_chain_phases := item.get("kill_chain_phases"):
                indicator_kwargs["kill_chain_phases"] = [
                    KillChainPhase(**{**kw, 'phase_name': kw['phase_name'].replace('_', '-')})
                    for kw in kill_chain_phases
                ]
            try:
                indicator = Indicator(**indicator_kwargs)
            except InvalidValueError as e:
                log.warning("Can't map indicator `%s`: %s", item.get("id"), e)
                continue
            r1 = Relationship(
                id=pycti.StixCoreRelationship.generate_id(
                    relationship_type="indicates",
                    source_ref=indicator.id,
                    target_ref=threat_object.id),
                source_ref=indicator,
                relationship_type="indicates",
                target_ref=threat_object,
                created_by_ref=author_identity,
                labels=[PLATFORM_VERITY471],
                object_marking_refs=[MARKING]
            )

            for stix_object in [
                threat_object,
                indicator,
                r1,
                author_identity,
                MARKING,
            ]:
                container.add(stix_object)

            try:
                observable = mapping_config.entities_mapper(**mapping_config.kwargs_extractor(item))
            except InvalidValueError as e:
                log.warning("Can't map observable `%s`: %s", item.get('id'), e)
            else:
                if observable:
                    r2 = Relationship(
                        id=pycti.StixCoreRelationship.generate_id(
                            relationship_type="based-on",
                            source_ref=indicator.id,
                            target_ref=observable.id),
                        source_ref=indicator,
                        relationship_type="based-on",
                        target_ref=observable,
                        created_by_ref=author_identity,
                        labels=[PLATFORM_VERITY471],
                        object_marking_refs=[MARKING]
                    )
                    container.add(observable)
                    container.add(r2)

        if container:
            bundle = Bundle(*container.get(), allow_custom=True)
            return bundle

    @staticmethod
    def _is_revoked(item: dict) -> bool:
        return bool((item.get("revocation") or {}).get("revoked"))

    @staticmethod
    def _is_expired(item: dict, now: datetime.datetime) -> bool:
        """
        Whether `expiration_ts` is now or earlier. A value that can't be read counts
        as not expired, so the indicator is kept.
        """
        value = _parse_datetime(item.get("expiration_ts"), item)
        return bool(value) and value <= now
