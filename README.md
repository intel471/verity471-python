# Verity471

The official Python SDK for the Verity471 API.

The client abstracts low-level API concerns by performing automatic query and payload validation and exposing a clean, typed interface to Verity471 data.

It also bridges the gap to standard CTI workflows by providing built-in STIX mapping for supported 
data items, allowing easier integration with threat intelligence platforms.

API bindings are generated via [OpenAPI Generator](https://openapi-generator.tech), with manual extensions for validation and STIX support.

- API version: 1.1.17
  - creds: 1.0.6
  - indicators: 1.0.1
  - malware: 1.0.3
  - reports: 1.0.9
  - sources: 1.0.11
  - actors: 1.0.3
  - watchers: 1.0.4
  - observables: 1.0.4
  - entities: 1.0.5
  - girs: 1.0.1
  - marketplaces: 1.0.1

- Package version: 1.3.3
- Generator version: 7.27.0
- Build package: org.openapitools.codegen.languages.PythonClientCodegen

## Requirements.

Python >= 3.10 

## Installation

### Install from PyPI (recommended)

```sh
pip install verity471
```

This installs the core SDK without optional STIX support.

#### Optional features

STIX support:

```
pip install "verity471[stix]"
```

Development and test dependencies:

```
pip install "verity471[test]"
```

Both extras can be installed together:

```
pip install "verity471[stix,test]"
```

### Install from GitHub

You can also install the SDK directly from the Git repository:

```sh
pip install git+ssh://git@github.com/intel471/verity471-python.git
```

With extras:

```
pip install "git+ssh://git@github.com/intel471/verity471-python.git#egg=verity471[stix,test]"
```

## Getting Started

Please follow the [installation procedure](#installation--usage) and then run the following:

```python

import verity471
from verity471.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to https://api.intel471.cloud
# See configuration.py for a list of all supported configuration parameters.
configuration = verity471.Configuration(
    host = "https://api.intel471.cloud"
)

# The client must configure the authentication and authorization parameters
# in accordance with the API server security policy.
# Examples for each auth method are provided below, use the example that
# satisfies your auth use case.

# Configure HTTP basic authorization: basicAuth
configuration = verity471.Configuration(
    username = os.environ["USERNAME"],
    password = os.environ["PASSWORD"]
)


# Enter a context with an instance of the API client
with verity471.ApiClient(configuration) as api_client:

    # Create an instance of the API class
    api_instance = verity471.IndicatorsApi(api_client)

    threat_type = 'malware' # str | Search indicators by threat type
    malware_family_name = 'trickbot' # str | Search indicators by malware family
    var_from = 1767225600000 # int | Search from specific date (UNIX timestamp in milliseconds)
    size = 10 # int | Number from 1 to 1000 (default to 1000)

    try:
        # Indicators stream
        api_response = api_instance.get_indicators_stream(threat_type=threat_type, malware_family_name=malware_family_name, var_from=var_from, size=size)
        print("The response of IndicatorsApi->get_indicators_stream:\n")
        pprint(api_response)
    except ApiException as e:
        print("Exception when calling IndicatorsApi->get_indicators_stream: %s\n" % e)

```

## Serialization

Each call to an API instance returns a structure composed of Python objects. The response can be serialized into one of the common formats, if needed.

### Python dict

To convert the response into a Python `dict`, call the `to_dict()` method on the response object.

```
serialized = api_response.to_dict()
```

### STIX format

> **Note**  
> STIX support requires optional dependencies.  
> Install with:
>
> ```sh
> pip install "verity471[stix]"
> ```

To convert the response into the [STIX format (v2.1)](https://docs.oasis-open.org/cti/stix/v2.1/os/stix-v2.1-os.html), call the `to_stix()` method on the response object.
This method converts the API response into the corresponding STIX objects and returns them wrapped in a `Bundle` object (from the [stix2](https://pypi.org/project/stix2/) package).
The `Bundle` object can be serialized into a JSON string using its `serialize()` method.

```
bundle = api_response.to_stix()
json_repr = bundle.serialize()
```

Some responses can be augmented with additional data obtained via extra API calls. This applies 
only to report-related stream endpoints.

Stream endpoints are designed for search. When a report is large, the returned payload may be truncated: 
inline images are always removed, and in some cases entire fields are omitted. When fields are omitted, 
the `is_truncated` flag is set to `true`. As a result, the streamed representation may not contain the 
full report content.

If an instance of `verity471.verity_stix.STIXMapperSettings` is passed to the `to_stix()` method 
with the `report_full_content` flag set to `True`, the mapper will issue additional API calls to 
retrieve the full representation of each truncated report referenced in the stream results. This makes it possible
to call a stream (search) endpoint and serialize the results into STIX while still obtaining complete 
report data.

The `STIXMapperSettings` instance must be initialized with the `verity471` package and an 
initialized `api_client`.

For the complete list of available settings, see the implementation of the `STIXMapperSettings` 
class in [verity471/verity_stix/__init__.py](verity471/verity_stix/__init__.py).

```
import verity471
from verity471.verity_stix import STIXMapperSettings

configuration = verity471.Configuration(...)

with verity471.ApiClient(configuration) as api_client:
    api_instance = verity471.ReportsApi(api_client)
    api_response = api_instance.get_reports_info_stream(size=1)
    mapper_settings = STIXMapperSettings(
        verity471,
        api_client,
        report_full_content=True
    )
    bundle = api_response.to_stix(mapper_settings)
```

If the objects returned by the endpoint for some reason can't be mapped into STIX format, an `EmptyBundle` exception will be raised.

At the moment, the following API methods provide the response in STIX format:

Client's class/method | API endpoint | Produced outcome
------------------------|-------------|-----------------
`IndicatorsApi.get_indicators_stream` | `/indicators/stream` | `Indicator` and `Malware` SDOs related using `Relationship` object; `URL`, `IPv4Address`, `File`, `DomainName` or `EmailAddress` Observable related to the `Indicator` SDO using `Relationship` object. A revoked indicator (`revocation.revoked`) gets `revoked: true`, no `valid_until` and `x_opencti_score` 0, which is what OpenCTI needs to revoke an indicator it already has; OpenCTI does not un-revoke it if it later comes back as active. Records with the same pattern map to one `Indicator`: within a page an active one wins over a revoked one, across pages the later one wins. Set `skip_expired_indicators=True` to leave out indicators whose `expiration_ts` has passed, e.g. for an initial backfill; keep it off for incremental runs, so updates and revocations of indicators already ingested still get through
`IndicatorsApi.get_indicator_by_id` | `/indicators/{id}` |
`ReportsApi.get_reports_breach_alert_stream` | `/reports/breach-alert/stream` | `Report` SDOs with related entities/victims via `object_refs` (`Identity`/Org, `Malware`, `ThreatActor`, `Vulnerability` and observables like `URL`, `DomainName`, `IPv4Address`, `IPv6Address`, `EmailAddress`, `AutonomousSystem`, `File`, `UserAccount`, `CryptocurrencyWallet`). Victims' countries, regions and sectors and the report's locations are added as `Location` (country with ISO 3166-1 codes, region) and sector `Identity` (`identity_class` `class`) objects, named as in [OpenCTI's reference datasets](https://github.com/OpenCTI-Platform/datasets) so they merge with them, with victim `located-at` country and `part-of` sector relationships; set `map_locations_and_sectors=False` to leave them out. In breach alerts the actor (`actor_or_group`) `targets` each victim (with the alert's date as `start_time`) and, unless `map_locations_and_sectors=False`, the victim's country and sector
`ReportsApi.get_reports_breach_alert_id` | `/reports/breach-alert/{id}` |
`ReportsApi.get_reports_fintel_stream` | `/reports/fintel/stream` |
`ReportsApi.get_reports_fintel_id` | `/reports/fintel/{id}` |
`ReportsApi.get_reports_geopol_stream` | `/reports/geopol/stream` |
`ReportsApi.get_reports_geopol_id` | `/reports/geopol/{id}` |
`ReportsApi.get_reports_info_stream` | `/reports/info/stream` |
`ReportsApi.get_reports_info_id` | `/reports/info/{id}` |
`ReportsApi.get_reports_malware_stream` | `/reports/malware/stream` |
`ReportsApi.get_reports_malware_id` | `/reports/malware/{id}` |
`ReportsApi.get_reports_spot_stream` | `/reports/spot/stream` |
`ReportsApi.get_reports_spot_id` | `/reports/spot/{id}` |
`ReportsApi.get_reports_vulnerability_stream` | `/reports/vulnerability/stream` | `Vulnerability` SDOs 
`ReportsApi.get_reports_vulnerability_id` | `/reports/vulnerability/{id}` |  
`SourcesApi.get_forums_posts_stream` | `/forums/posts/stream` | `Channel`(s) (forum → sub-forum → thread) + `Media-Content` (the post) joined by `publishes`; author handle as an individual `Identity`; extracted entities as observables; attachments as `File`
`SourcesApi.get_forums_posts_post_id` | `/forums/posts/{id}` |
`SourcesApi.get_forums_private_messages_stream` | `/forums/private-messages/stream` | `Channel` + `Media-Content` joined by `publishes`; sender/recipient handles as individual `Identity` objects
`SourcesApi.get_forums_private_messages_private_message_id` | `/forums/private-messages/{id}` |
`SourcesApi.get_messaging_services_messages_stream` | `/messaging-services/messages/stream` | `Channel` (server/room) + `Media-Content` joined by `publishes`; author handle as an individual `Identity`; attachments as `File`
`SourcesApi.get_messaging_services_messages_message_id` | `/messaging-services/messages/{id}` |
`SourcesApi.get_data_leak_sites_posts_stream` | `/data-leak-sites/posts/stream` | `Channel` (site) + `Media-Content` (the post) joined by `publishes`; attachments as `File`
`CredentialsApi.get_credentials_stream` | `/credentials/stream` | `UserAccount` (cleartext password in `credential` unless `credentials_include_plain_password=False`) + `EmailAddress` (`belongs_to_ref`), `DomainName` and stealer `Malware` linked via `Relationship`. A whole page maps to one deduplicated `Bundle`; items that fail to map are logged and skipped
`CredentialsApi.get_credentials_id` | `/credentials/{id}` |
`CredentialsApi.get_credentials_occurrences_id` | `/credentials/occurrences/{id}` | As above (single item only; the occurrences stream page wrapper is not mapped)
`CredentialsApi.get_credential_sets_id` | `/credential-sets/{id}` | victim organization `Identity` objects (breach metadata is carried by the alert `Incident`); single item only, the stream page wrapper is not mapped
`EventsApi.get_events_stream` | `/events/stream` | `Malware` (`is_family`) + C2 `Infrastructure` + `URL`/`IPv4Address`/`File` observables joined via `uses`/`consists-of`
`EventsApi.get_event_by_id` | `/events/{id}` |
`MalwareApi.get_malware_list` | `/malware` | `Malware` (`is_family`) + `Software` (OS/platform) linked via `Relationship`
`MalwareApi.get_malware_family_by_id` | `/malware/{id}` |
`MarketplacesApi.get_marketplaces_stream` | `/marketplaces/stream` | `Channel` (`channel_type` `marketplace`); tier and active status in the description
`MarketplacesApi.get_marketplaces_marketplace_id` | `/marketplaces/{marketplace_id}` |
`MarketplacesApi.get_vendors_stream` | `/vendors/stream` | vendor handle as an individual `Identity` (rating and valid-goods rates in the description) `related-to` its marketplace `Channel`
`MarketplacesApi.get_vendors_vendor_id` | `/vendors/{vendor_id}` |
`MarketplacesApi.get_products_stream` | `/products/stream` | listing as `Media-Content` published by the marketplace `Channel` and related to the vendor `Identity`; bot listings add the infected machine's `IPv4Address` and the stealer `Malware`, proxy listings the proxy `IPv4Address` / `DomainName`. Personal data sold in listings is never mapped, and full card numbers in listing text are truncated to the first 6 and last 4 digits. The marketplace is fetched with an extra API call when `api_client` is set on `STIXMapperSettings` (cached per mapping run); without it the `Channel` is omitted
`MarketplacesApi.get_products_product_id` | `/products/{product_id}` |
`MarketplacesApi.get_resources_stream` | `/resources/stream` | `DomainName` / `URL` of the site whose data is in a bot's stealer log (labels show whether login, password or cookies are included), `related-to` the bot listing, which is fetched and mapped as above when `api_client` is set
`MarketplacesApi.get_resources_resource_id` | `/resources/{resource_id}` |
`AlertsApi.get_alerts_stream` | `/alerts/stream` | Each alert's target is resolved (extra API calls, see `fetch_alert_targets`) and mapped as above, then wrapped in an `Incident` (`incident_type` `alert` or `data-breach`) carrying watcher labels + a portal reference and linked `related-to` the content. Requires `api_client` on `STIXMapperSettings`; set `alerts_create_incident=False` to emit the content without the wrapping `Incident`. Report targets are fetched with inline images (as when mapping a report directly) unless `report_full_content=False`

*Empty cells inherit the value from the previous row.*

## Helper: `fetch_alert_targets`

The alerts stream endpoint returns lightweight `StreamingWatcherAlert` objects that carry metadata
(status, watcher IDs, timestamps, highlights) but not the actual content the alert refers to.
`fetch_alert_targets` resolves each alert's API link in parallel and pairs it with the fully
fetched target object — a report, forum post, credential, indicator, marketplace product, or any other
supported type.

When a target cannot be fetched (no link, no known SDK route, forbidden, or an unexpected error),
the alert is still returned by default with `target=None` and a `status` explaining why, so nothing
is silently lost. Pass `skip_missing_targets=True` to omit such alerts instead.

```python
from verity471.helpers import fetch_alert_targets, AlertTarget, AlertTargetStatus
```

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `alerts_response` | `StreamingAlertsResponse` | *(required)* | The page returned by `AlertsApi.get_alerts_stream()`. |
| `api_client` | `ApiClient` | *(required)* | An active `ApiClient` instance (must share credentials with the alerts call). |
| `raise_on_error` | `bool` | `False` | When `True`, re-raise unexpected errors (and the missing-link error) instead of recording them on the result. |
| `skip_missing_targets` | `bool` | `False` | When `True`, alerts whose target cannot be fetched are omitted from the result. When `False` (default), they are returned with `target=None` and a failure `status`. |
| `include_inline_images` | `bool` | `True` | When `True` (default), report targets are fetched with their images embedded in the body as base64 data URIs. Set to `False` for smaller responses, leaving the images as bare attachment URLs. Ignored by target types that have no such option. |

### Returns

A list of `AlertTarget` objects in the same order as `alerts_response.alerts`.

Each `AlertTarget` exposes:

| Attribute | Type | Description |
|---|---|---|
| `.alert` | `StreamingWatcherAlert` | The original alert object (status, watcher IDs, timestamps, highlights, etc.). |
| `.target` | model instance or `None` | The resolved API object (report, post, credential, …). `None` when the URL could not be mapped to a known SDK route. |
| `.status` | `AlertTargetStatus` | Outcome of the target fetch: `OK`, `NO_LINK`, `UNRESOLVABLE`, `FORBIDDEN`, or `ERROR`. Anything other than `OK` means `.target` is `None`. |
| `.status_reason` | `str \| None` | Human-readable detail for a non-`OK` status (the unresolvable URL, the underlying error message, …). `None` when `.status` is `OK`. |
| `.target_summary` | `str \| None` | A compact, human-readable one-liner describing the target. HTML-bearing fields (report bodies and titles, forum posts, chat messages) are reduced to plain text, so the summary is safe to render as-is. Falls back to a summary built from the alert envelope when the target is missing or not summarizable. |
| `.watcher` | `GetWatcherResponse \| None` | The full watcher object that triggered this alert (name, DSL query, mute status, etc.). `None` if the watcher ID was not found in the user's watcher list. |
| `.watcher_group` | `GetWatcherGroupResponse \| None` | The full watcher group object the watcher belongs to (name, description, etc.). `None` if not found. |

Watcher and group data is fetched once per `fetch_alert_targets` call (two parallel API requests) and
shared by reference across all `AlertTarget` objects — there is no duplication even when many alerts
share the same watcher.

### Example usage

```python
import verity471
from verity471.helpers import fetch_alert_targets

configuration = verity471.Configuration(
    username="your_username",
    password="your_password",
)

with verity471.ApiClient(configuration) as api_client:
    alerts_api = verity471.AlertsApi(api_client)
    alerts_response = alerts_api.get_alerts_stream(size=10)

    targets = fetch_alert_targets(alerts_response, api_client)
    for t in targets:
        watcher_name = t.watcher.name if t.watcher else None
        group_name = t.watcher_group.name if t.watcher_group else None
        print(t.alert.source_type, t.alert.status, watcher_name, group_name, t.target_summary)
```

### Example output

```
fintel read threat_actor Ransomware actors [Fintel] Threat Landscape: Q1 2025 Summary | 2025-03-15T12:00:00Z | Key findings from the first quarter include…
forum_post unread ddos_monitor My Watchers [Forum Post] Selling access to corporate VPN… | 2025-03-14T08:30:00Z
credential_occurrence unread cred_watcher Credential Alerts [Credential Occurrence] https://example.com/login | email | 2025-03-13T10:00:00Z
malware_report read malware_tracker My Watchers [Malware Report] New variant of Lumma Stealer | 2025-03-12T15:45:00Z | A new variant has been observed…
```

## Helper: `get_latest`

Stream endpoints return data in ascending (oldest-first) order only — there is no way to sort
descending or jump directly to the most recent page. `get_latest` works around this by probing the
API with a small time window, expanding it until enough items exist, and then fetching and slicing
the tail.

```python
from verity471.helpers import get_latest
```

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `stream_method` | callable | *(required)* | A bound stream API method, e.g. `reports_api.get_reports_spot_stream`. Must end with `_stream`. |
| `n` | `int` | *(required)* | Number of most-recent items to return. |
| `**kwargs` | | | Additional filter parameters forwarded verbatim to the stream method (e.g. `malware_family_name`, `threat_type`, `girs`). Do not pass `var_from`, `until`, `size`, or `cursor` — these are managed internally. |

### Returns

A list of at most `n` items in ascending order (oldest first), so the last element is always the
single most-recent item. When fewer than `n` items exist in the full history, the function returns
however many are available.

### How probing works

The helper issues lightweight `size=1` probe calls to count matching items in progressively wider
time windows (doubling each round), starting from an endpoint-specific seed tuned to typical data
density. Once `count >= n`, the helper drains that window by paging through the cursor and keeps
only the newest `n` items. Because responses are best-effort — a page may contain fewer items than
requested when the payload is large — paging continues until the window is drained or an empty page
arrives, rather than assuming one request returns the whole window.

### Example usage

```python
import verity471
from verity471.helpers import get_latest

configuration = verity471.Configuration(
    username="your_username",
    password="your_password",
)

with verity471.ApiClient(configuration) as api_client:
    reports_api = verity471.ReportsApi(api_client)

    # 20 most recent spot reports
    reports = get_latest(reports_api.get_reports_spot_stream, n=20)
    for r in reports:
        print(r.title, r.released_ts)

    # 50 most recent malware events for a specific family
    events_api = verity471.EventsApi(api_client)
    events = get_latest(
        events_api.get_events_stream,
        n=50,
        malware_family_name="Cobalt Strike",
    )
```

## Documentation for API Endpoints

All URIs are relative to *https://api.intel471.cloud*

Class | Method | HTTP request | Description
------------ | ------------- | ------------- | -------------
*ActorsApi* | [**get_actors_stream**](docs/ActorsApi.md#get_actors_stream) | **GET** /integrations/actors/v1/actors/stream | Retrieve a stream of actors
*AlertsApi* | [**get_alerts_stream**](docs/AlertsApi.md#get_alerts_stream) | **GET** /integrations/watchers/v1/alerts/stream | Get alerts for the current user in a stream way
*AlertsApi* | [**put_alerts_id_status**](docs/AlertsApi.md#put_alerts_id_status) | **PUT** /integrations/watchers/v1/alerts/{id}/{status} | Change status of an alert
*CredentialsApi* | [**get_credential_sets_accessed_domains_stream**](docs/CredentialsApi.md#get_credential_sets_accessed_domains_stream) | **GET** /integrations/creds/v1/credential-sets/accessed-domains/stream | Credential set accessed domains stream
*CredentialsApi* | [**get_credential_sets_accessed_urls_stream**](docs/CredentialsApi.md#get_credential_sets_accessed_urls_stream) | **GET** /integrations/creds/v1/credential-sets/accessed-urls/stream | Credential set accessed url stream
*CredentialsApi* | [**get_credential_sets_id**](docs/CredentialsApi.md#get_credential_sets_id) | **GET** /integrations/creds/v1/credential-sets/{id} | Get credential set by ID
*CredentialsApi* | [**get_credential_sets_stream**](docs/CredentialsApi.md#get_credential_sets_stream) | **GET** /integrations/creds/v1/credential-sets/stream | Credential set stream
*CredentialsApi* | [**get_credentials_id**](docs/CredentialsApi.md#get_credentials_id) | **GET** /integrations/creds/v1/credentials/{id} | Get credential by ID
*CredentialsApi* | [**get_credentials_occurrences_id**](docs/CredentialsApi.md#get_credentials_occurrences_id) | **GET** /integrations/creds/v1/credentials/occurrences/{id} | Get credential occurrence by ID
*CredentialsApi* | [**get_credentials_occurrences_stream**](docs/CredentialsApi.md#get_credentials_occurrences_stream) | **GET** /integrations/creds/v1/credentials/occurrences/stream | Credential occurrence stream
*CredentialsApi* | [**get_credentials_stream**](docs/CredentialsApi.md#get_credentials_stream) | **GET** /integrations/creds/v1/credentials/stream | Credential stream
*EntitiesApi* | [**get_entities_stream**](docs/EntitiesApi.md#get_entities_stream) | **GET** /integrations/entities/v1/entities/stream | Retrieve a stream of entities
*EventsApi* | [**get_event_by_id**](docs/EventsApi.md#get_event_by_id) | **GET** /integrations/malware-intel/v1/events/{id} | Get event by id
*EventsApi* | [**get_events_stream**](docs/EventsApi.md#get_events_stream) | **GET** /integrations/malware-intel/v1/events/stream | Stream malware events using a cursor
*GIRsApi* | [**get_list_of_girs_in_a_hierarchical_structure**](docs/GIRsApi.md#get_list_of_girs_in_a_hierarchical_structure) | **GET** /integrations/girs/v1/girs/tree | 
*IndicatorsApi* | [**get_indicator_by_id**](docs/IndicatorsApi.md#get_indicator_by_id) | **GET** /integrations/indicators/v1/indicators/{id} | Get indicator by id
*IndicatorsApi* | [**get_indicators_stream**](docs/IndicatorsApi.md#get_indicators_stream) | **GET** /integrations/indicators/v1/indicators/stream | Stream indicators using a cursor
*MalwareApi* | [**get_malware_family_by_id**](docs/MalwareApi.md#get_malware_family_by_id) | **GET** /integrations/malware-intel/v1/malware/{id} | Get malware family details by id
*MalwareApi* | [**get_malware_file**](docs/MalwareApi.md#get_malware_file) | **GET** /integrations/malware-intel/v1/malware/files/{file_name}/download | Get malware file using sha256
*MalwareApi* | [**get_malware_list**](docs/MalwareApi.md#get_malware_list) | **GET** /integrations/malware-intel/v1/malware | Get list of malware families.
*MarketplacesApi* | [**get_marketplaces_marketplace_id**](docs/MarketplacesApi.md#get_marketplaces_marketplace_id) | **GET** /integrations/marketplaces/v1/marketplaces/{marketplace_id} | Get a marketplace by id
*MarketplacesApi* | [**get_marketplaces_stream**](docs/MarketplacesApi.md#get_marketplaces_stream) | **GET** /integrations/marketplaces/v1/marketplaces/stream | Get marketplaces (stream)
*MarketplacesApi* | [**get_products_product_id**](docs/MarketplacesApi.md#get_products_product_id) | **GET** /integrations/marketplaces/v1/products/{product_id} | Get a product by id
*MarketplacesApi* | [**get_products_stream**](docs/MarketplacesApi.md#get_products_stream) | **GET** /integrations/marketplaces/v1/products/stream | Get products (stream)
*MarketplacesApi* | [**get_resources_resource_id**](docs/MarketplacesApi.md#get_resources_resource_id) | **GET** /integrations/marketplaces/v1/resources/{resource_id} | Get a resource by id
*MarketplacesApi* | [**get_resources_stream**](docs/MarketplacesApi.md#get_resources_stream) | **GET** /integrations/marketplaces/v1/resources/stream | Get resources (stream)
*MarketplacesApi* | [**get_vendors_stream**](docs/MarketplacesApi.md#get_vendors_stream) | **GET** /integrations/marketplaces/v1/vendors/stream | Get vendors (stream)
*MarketplacesApi* | [**get_vendors_vendor_id**](docs/MarketplacesApi.md#get_vendors_vendor_id) | **GET** /integrations/marketplaces/v1/vendors/{vendor_id} | Get a vendor by id
*ObservablesApi* | [**get_observables_stream**](docs/ObservablesApi.md#get_observables_stream) | **GET** /integrations/observables/v1/observables/stream | Retrieve a stream of observables
*ReportsApi* | [**get_reports_breach_alert_id**](docs/ReportsApi.md#get_reports_breach_alert_id) | **GET** /integrations/intel-report/v1/reports/breach-alert/{id} | Get a breach alert report details
*ReportsApi* | [**get_reports_breach_alert_stream**](docs/ReportsApi.md#get_reports_breach_alert_stream) | **GET** /integrations/intel-report/v1/reports/breach-alert/stream | Get all breach alert reports (stream)
*ReportsApi* | [**get_reports_fintel_id**](docs/ReportsApi.md#get_reports_fintel_id) | **GET** /integrations/intel-report/v1/reports/fintel/{id} | Get a fintel report details
*ReportsApi* | [**get_reports_fintel_report_id_attachments_attachment_id**](docs/ReportsApi.md#get_reports_fintel_report_id_attachments_attachment_id) | **GET** /integrations/intel-report/v1/reports/fintel/{report_id}/attachments/{attachment_id} | Get attachment for fintel report
*ReportsApi* | [**get_reports_fintel_stream**](docs/ReportsApi.md#get_reports_fintel_stream) | **GET** /integrations/intel-report/v1/reports/fintel/stream | Get all fintel reports (stream)
*ReportsApi* | [**get_reports_geopol_id**](docs/ReportsApi.md#get_reports_geopol_id) | **GET** /integrations/intel-report/v1/reports/geopol/{id} | Get a geopol report details
*ReportsApi* | [**get_reports_geopol_report_id_attachments_attachment_id**](docs/ReportsApi.md#get_reports_geopol_report_id_attachments_attachment_id) | **GET** /integrations/intel-report/v1/reports/geopol/{report_id}/attachments/{attachment_id} | Get attachment for geopol report
*ReportsApi* | [**get_reports_geopol_stream**](docs/ReportsApi.md#get_reports_geopol_stream) | **GET** /integrations/intel-report/v1/reports/geopol/stream | Get all geopol reports (stream)
*ReportsApi* | [**get_reports_id_download_as_pdf**](docs/ReportsApi.md#get_reports_id_download_as_pdf) | **GET** /integrations/intel-report/v1/reports/{id}/download-as-pdf | Get a report as PDF
*ReportsApi* | [**get_reports_info_id**](docs/ReportsApi.md#get_reports_info_id) | **GET** /integrations/intel-report/v1/reports/info/{id} | Get an info report details
*ReportsApi* | [**get_reports_info_report_id_attachments_attachment_id**](docs/ReportsApi.md#get_reports_info_report_id_attachments_attachment_id) | **GET** /integrations/intel-report/v1/reports/info/{report_id}/attachments/{attachment_id} | Get attachment for info report
*ReportsApi* | [**get_reports_info_stream**](docs/ReportsApi.md#get_reports_info_stream) | **GET** /integrations/intel-report/v1/reports/info/stream | Get all info reports (stream)
*ReportsApi* | [**get_reports_malware_id**](docs/ReportsApi.md#get_reports_malware_id) | **GET** /integrations/intel-report/v1/reports/malware/{id} | Get a malware report details
*ReportsApi* | [**get_reports_malware_report_id_attachments_attachment_id**](docs/ReportsApi.md#get_reports_malware_report_id_attachments_attachment_id) | **GET** /integrations/intel-report/v1/reports/malware/{report_id}/attachments/{attachment_id} | Get attachment for malware report
*ReportsApi* | [**get_reports_malware_stream**](docs/ReportsApi.md#get_reports_malware_stream) | **GET** /integrations/intel-report/v1/reports/malware/stream | Get all malware reports (stream)
*ReportsApi* | [**get_reports_spot_id**](docs/ReportsApi.md#get_reports_spot_id) | **GET** /integrations/intel-report/v1/reports/spot/{id} | Get a spot report details
*ReportsApi* | [**get_reports_spot_stream**](docs/ReportsApi.md#get_reports_spot_stream) | **GET** /integrations/intel-report/v1/reports/spot/stream | Get all spot reports (stream)
*ReportsApi* | [**get_reports_stream**](docs/ReportsApi.md#get_reports_stream) | **GET** /integrations/intel-report/v1/reports/stream | Get all reports (stream)
*ReportsApi* | [**get_reports_vulnerability_id**](docs/ReportsApi.md#get_reports_vulnerability_id) | **GET** /integrations/intel-report/v1/reports/vulnerability/{id} | Get a vulnerability report details
*ReportsApi* | [**get_reports_vulnerability_id_download_as_pdf**](docs/ReportsApi.md#get_reports_vulnerability_id_download_as_pdf) | **GET** /integrations/intel-report/v1/reports/vulnerability/{id}/download-as-pdf | Get a vulnerability report as PDF
*ReportsApi* | [**get_reports_vulnerability_stream**](docs/ReportsApi.md#get_reports_vulnerability_stream) | **GET** /integrations/intel-report/v1/reports/vulnerability/stream | Get all vulnerabilities reports (stream)
*SourcesApi* | [**get_data_leak_sites_file_listings_id**](docs/SourcesApi.md#get_data_leak_sites_file_listings_id) | **GET** /integrations/sources/v1/data-leak-sites/file-listings/{id} | Get a data leak site file listing content
*SourcesApi* | [**get_data_leak_sites_file_listings_id_details**](docs/SourcesApi.md#get_data_leak_sites_file_listings_id_details) | **GET** /integrations/sources/v1/data-leak-sites/file-listings/{id}/details | Get data leak site file or file listing details by id
*SourcesApi* | [**get_data_leak_sites_posts_id**](docs/SourcesApi.md#get_data_leak_sites_posts_id) | **GET** /integrations/sources/v1/data-leak-sites/posts/{id} | Get a data leak site post by id
*SourcesApi* | [**get_data_leak_sites_posts_stream**](docs/SourcesApi.md#get_data_leak_sites_posts_stream) | **GET** /integrations/sources/v1/data-leak-sites/posts/stream | Get data leak sites posts (stream)
*SourcesApi* | [**get_forums_posts_post_id**](docs/SourcesApi.md#get_forums_posts_post_id) | **GET** /integrations/sources/v1/forums/posts/{post_id} | Get a forum post by id
*SourcesApi* | [**get_forums_posts_stream**](docs/SourcesApi.md#get_forums_posts_stream) | **GET** /integrations/sources/v1/forums/posts/stream | Get forums posts (stream)
*SourcesApi* | [**get_forums_private_messages_private_message_id**](docs/SourcesApi.md#get_forums_private_messages_private_message_id) | **GET** /integrations/sources/v1/forums/private-messages/{private_message_id} | Get a private message by id
*SourcesApi* | [**get_forums_private_messages_stream**](docs/SourcesApi.md#get_forums_private_messages_stream) | **GET** /integrations/sources/v1/forums/private-messages/stream | Get forums private messages (stream)
*SourcesApi* | [**get_images_image_type_hash**](docs/SourcesApi.md#get_images_image_type_hash) | **GET** /integrations/sources/v1/images/{image_type}/{hash} | Download image by type and hash
*SourcesApi* | [**get_images_image_type_hash_name**](docs/SourcesApi.md#get_images_image_type_hash_name) | **GET** /integrations/sources/v1/images/{image_type}/{hash}/{name} | Download image by type hash and name
*SourcesApi* | [**get_messaging_services_messages_message_id**](docs/SourcesApi.md#get_messaging_services_messages_message_id) | **GET** /integrations/sources/v1/messaging-services/messages/{message_id} | Get a chat message by id
*SourcesApi* | [**get_messaging_services_messages_stream**](docs/SourcesApi.md#get_messaging_services_messages_stream) | **GET** /integrations/sources/v1/messaging-services/messages/stream | Get chat messages (stream)
*WatchersApi* | [**get_watcher_groups**](docs/WatchersApi.md#get_watcher_groups) | **GET** /integrations/watchers/v1/watcher-groups | Get list of watcher groups for user
*WatchersApi* | [**get_watchers**](docs/WatchersApi.md#get_watchers) | **GET** /integrations/watchers/v1/watchers | Get list of watchers for the current user


## Documentation For Models

 - [AccountBasicInfo](docs/AccountBasicInfo.md)
 - [AccountDetails](docs/AccountDetails.md)
 - [Activity](docs/Activity.md)
 - [ActivityLocation](docs/ActivityLocation.md)
 - [ActivityResponse](docs/ActivityResponse.md)
 - [Actor](docs/Actor.md)
 - [ActorObject](docs/ActorObject.md)
 - [ActorStreamPage](docs/ActorStreamPage.md)
 - [ActorSubjectOfReport](docs/ActorSubjectOfReport.md)
 - [AdmiraltyCode](docs/AdmiraltyCode.md)
 - [AllMalwareProfiles](docs/AllMalwareProfiles.md)
 - [ApkMeta](docs/ApkMeta.md)
 - [ArticleBasicInfo](docs/ArticleBasicInfo.md)
 - [ArticleDetails](docs/ArticleDetails.md)
 - [Assessment](docs/Assessment.md)
 - [AttachmentClassification](docs/AttachmentClassification.md)
 - [AttachmentData](docs/AttachmentData.md)
 - [AuthorActor1](docs/AuthorActor1.md)
 - [AvailableInfo](docs/AvailableInfo.md)
 - [BadRequest](docs/BadRequest.md)
 - [BankBasicInfo](docs/BankBasicInfo.md)
 - [BankDetails](docs/BankDetails.md)
 - [BotDetails](docs/BotDetails.md)
 - [BotInfostealerInfo](docs/BotInfostealerInfo.md)
 - [BotOtherInfo](docs/BotOtherInfo.md)
 - [BotSettings](docs/BotSettings.md)
 - [BreachAlertByIdResponse](docs/BreachAlertByIdResponse.md)
 - [BreachAlertResponse](docs/BreachAlertResponse.md)
 - [BreachAlertsResponseStream](docs/BreachAlertsResponseStream.md)
 - [BulletproofHosting](docs/BulletproofHosting.md)
 - [CardBasicInfo](docs/CardBasicInfo.md)
 - [CardDetails](docs/CardDetails.md)
 - [Certificate](docs/Certificate.md)
 - [ChatMessageStream](docs/ChatMessageStream.md)
 - [ChatMessagesStreamingPage](docs/ChatMessagesStreamingPage.md)
 - [ChatRoomMessageStream](docs/ChatRoomMessageStream.md)
 - [ChatServerType](docs/ChatServerType.md)
 - [ChatServerTypeStream](docs/ChatServerTypeStream.md)
 - [Classification](docs/Classification.md)
 - [ClassificationResponse](docs/ClassificationResponse.md)
 - [Confidence](docs/Confidence.md)
 - [ConfidenceLevel](docs/ConfidenceLevel.md)
 - [Conflict](docs/Conflict.md)
 - [ControllerUrl](docs/ControllerUrl.md)
 - [CountryProfileResponse](docs/CountryProfileResponse.md)
 - [CredCredentialSetResponse](docs/CredCredentialSetResponse.md)
 - [CredDataResponse](docs/CredDataResponse.md)
 - [CredPasswordComplexityResponse](docs/CredPasswordComplexityResponse.md)
 - [CredPasswordResponse](docs/CredPasswordResponse.md)
 - [CredSetAccessedDomainDataResponse](docs/CredSetAccessedDomainDataResponse.md)
 - [CredSetAccessedUrlDataResponse](docs/CredSetAccessedUrlDataResponse.md)
 - [CredSetDataResponse](docs/CredSetDataResponse.md)
 - [CredSetStatisticsResponse](docs/CredSetStatisticsResponse.md)
 - [CredStatisticsResponse](docs/CredStatisticsResponse.md)
 - [CredentialOccurrenceCredResponse](docs/CredentialOccurrenceCredResponse.md)
 - [CredentialOccurrenceDataResponse](docs/CredentialOccurrenceDataResponse.md)
 - [CreditCard](docs/CreditCard.md)
 - [Cvss](docs/Cvss.md)
 - [DataLeakSiteFileListingDetailsResponse](docs/DataLeakSiteFileListingDetailsResponse.md)
 - [DataLeakSiteFileListingDownload](docs/DataLeakSiteFileListingDownload.md)
 - [DataLeakSiteFileListingFileRef](docs/DataLeakSiteFileListingFileRef.md)
 - [DataLeakSiteFileListingPostRef](docs/DataLeakSiteFileListingPostRef.md)
 - [DataLeakSiteFileListingThreadRef](docs/DataLeakSiteFileListingThreadRef.md)
 - [DataLeakSiteFileListingUrl](docs/DataLeakSiteFileListingUrl.md)
 - [DataLeakSiteFileListingWebsiteRef](docs/DataLeakSiteFileListingWebsiteRef.md)
 - [DataLeakSitePost](docs/DataLeakSitePost.md)
 - [DataLeakSitePost1](docs/DataLeakSitePost1.md)
 - [DataLeakSitePostItem](docs/DataLeakSitePostItem.md)
 - [DataLeakSitePostWebsite](docs/DataLeakSitePostWebsite.md)
 - [DataLeakSitePostsStreamingPage](docs/DataLeakSitePostsStreamingPage.md)
 - [DataLeakSitesWebsite](docs/DataLeakSitesWebsite.md)
 - [DatabaseBasicInfo](docs/DatabaseBasicInfo.md)
 - [DatabaseDetails](docs/DatabaseDetails.md)
 - [DigitalGoodBasicInfo](docs/DigitalGoodBasicInfo.md)
 - [DigitalGoodDetails](docs/DigitalGoodDetails.md)
 - [DocumentBasicInfo](docs/DocumentBasicInfo.md)
 - [DrugBasicInfo](docs/DrugBasicInfo.md)
 - [DrugDetails](docs/DrugDetails.md)
 - [EmbeddedWatcherGroupResponse](docs/EmbeddedWatcherGroupResponse.md)
 - [Encryption](docs/Encryption.md)
 - [Entities](docs/Entities.md)
 - [Entity](docs/Entity.md)
 - [EntityItem](docs/EntityItem.md)
 - [EntityStreamPage](docs/EntityStreamPage.md)
 - [EntityType](docs/EntityType.md)
 - [ErrorResponse](docs/ErrorResponse.md)
 - [ErrorResponseGirs](docs/ErrorResponseGirs.md)
 - [EventController](docs/EventController.md)
 - [EventData](docs/EventData.md)
 - [EventTag](docs/EventTag.md)
 - [EventsStream](docs/EventsStream.md)
 - [ExploitBasicInfo](docs/ExploitBasicInfo.md)
 - [ExploitDetails](docs/ExploitDetails.md)
 - [ExploitStatus](docs/ExploitStatus.md)
 - [File](docs/File.md)
 - [FileInfo](docs/FileInfo.md)
 - [FintelReportSubType](docs/FintelReportSubType.md)
 - [FintelReportsResponseStream](docs/FintelReportsResponseStream.md)
 - [FintelResponse](docs/FintelResponse.md)
 - [Forbidden](docs/Forbidden.md)
 - [Forum](docs/Forum.md)
 - [ForumObject](docs/ForumObject.md)
 - [ForumsPostsStreamingPage](docs/ForumsPostsStreamingPage.md)
 - [ForumsPrivateMessagesStreamingPage](docs/ForumsPrivateMessagesStreamingPage.md)
 - [ForumsResponse1](docs/ForumsResponse1.md)
 - [GIR](docs/GIR.md)
 - [GeoIp](docs/GeoIp.md)
 - [GeoIpObservables](docs/GeoIpObservables.md)
 - [GeopolReportDetailsResponse](docs/GeopolReportDetailsResponse.md)
 - [GeopolReportSubType](docs/GeopolReportSubType.md)
 - [GeopolReportsResponseStream](docs/GeopolReportsResponseStream.md)
 - [GetCredOccurrenceResponse](docs/GetCredOccurrenceResponse.md)
 - [GetCredOccurrenceResponseStream](docs/GetCredOccurrenceResponseStream.md)
 - [GetCredResponse](docs/GetCredResponse.md)
 - [GetCredResponseStream](docs/GetCredResponseStream.md)
 - [GetCredSetAccessedDomainResponse](docs/GetCredSetAccessedDomainResponse.md)
 - [GetCredSetAccessedDomainsResponseStream](docs/GetCredSetAccessedDomainsResponseStream.md)
 - [GetCredSetAccessedUrlResponse](docs/GetCredSetAccessedUrlResponse.md)
 - [GetCredSetAccessedUrlResponseStream](docs/GetCredSetAccessedUrlResponseStream.md)
 - [GetCredSetResponse](docs/GetCredSetResponse.md)
 - [GetCredSetResponseStream](docs/GetCredSetResponseStream.md)
 - [GetWatcherGroupResponse](docs/GetWatcherGroupResponse.md)
 - [GetWatcherGroupResponseWrapper](docs/GetWatcherGroupResponseWrapper.md)
 - [GetWatcherResponse](docs/GetWatcherResponse.md)
 - [GetWatcherResponseWrapper](docs/GetWatcherResponseWrapper.md)
 - [GirTree](docs/GirTree.md)
 - [GirsResponse](docs/GirsResponse.md)
 - [GirsTreeResponse](docs/GirsTreeResponse.md)
 - [Highlight](docs/Highlight.md)
 - [HighlightWatchers](docs/HighlightWatchers.md)
 - [Href](docs/Href.md)
 - [ImServer](docs/ImServer.md)
 - [ImageType](docs/ImageType.md)
 - [InGameItems](docs/InGameItems.md)
 - [IndicatorData](docs/IndicatorData.md)
 - [IndicatorsStream](docs/IndicatorsStream.md)
 - [Industries](docs/Industries.md)
 - [InfoReportResponse](docs/InfoReportResponse.md)
 - [InfoReportsResponseStream](docs/InfoReportsResponseStream.md)
 - [InfoStealerResponseOption](docs/InfoStealerResponseOption.md)
 - [InfoStealerResponseSet](docs/InfoStealerResponseSet.md)
 - [IntegrationMarketplaceResponse](docs/IntegrationMarketplaceResponse.md)
 - [IntegrationProductResponse](docs/IntegrationProductResponse.md)
 - [IntegrationResourceResponse](docs/IntegrationResourceResponse.md)
 - [IntegrationVendorResponse](docs/IntegrationVendorResponse.md)
 - [IntegrationsEvent](docs/IntegrationsEvent.md)
 - [IntegrationsIndicator](docs/IntegrationsIndicator.md)
 - [IntelligenceEstimateResponse](docs/IntelligenceEstimateResponse.md)
 - [InterestLevel](docs/InterestLevel.md)
 - [InternalServerError](docs/InternalServerError.md)
 - [Ipv4](docs/Ipv4.md)
 - [Isp](docs/Isp.md)
 - [IspData](docs/IspData.md)
 - [KillChainPhase](docs/KillChainPhase.md)
 - [Link](docs/Link.md)
 - [Links](docs/Links.md)
 - [LinksSource](docs/LinksSource.md)
 - [Location](docs/Location.md)
 - [Malware](docs/Malware.md)
 - [MalwareFamily](docs/MalwareFamily.md)
 - [MalwareReportResponse](docs/MalwareReportResponse.md)
 - [MalwareReportsResponseStream](docs/MalwareReportsResponseStream.md)
 - [MarketplacesStreamingPage](docs/MarketplacesStreamingPage.md)
 - [Motivation](docs/Motivation.md)
 - [NotFound](docs/NotFound.md)
 - [NotificationPreferenceType](docs/NotificationPreferenceType.md)
 - [NotificationSettingsResponse](docs/NotificationSettingsResponse.md)
 - [Observable](docs/Observable.md)
 - [ObservableStreamPage](docs/ObservableStreamPage.md)
 - [ObservableType](docs/ObservableType.md)
 - [PatchStatus](docs/PatchStatus.md)
 - [PaypalBasicInfo](docs/PaypalBasicInfo.md)
 - [PaypalDetails](docs/PaypalDetails.md)
 - [PersonalInfoBasicInfo](docs/PersonalInfoBasicInfo.md)
 - [PersonalInfoDetails](docs/PersonalInfoDetails.md)
 - [Poc](docs/Poc.md)
 - [PolicyInfo](docs/PolicyInfo.md)
 - [PostDetails1](docs/PostDetails1.md)
 - [PostResponse1](docs/PostResponse1.md)
 - [PriceEntry](docs/PriceEntry.md)
 - [PrivateMessageDetails1](docs/PrivateMessageDetails1.md)
 - [PrivateMessageResponse1](docs/PrivateMessageResponse1.md)
 - [ProcessingStatus](docs/ProcessingStatus.md)
 - [ProductKind](docs/ProductKind.md)
 - [ProductMeta](docs/ProductMeta.md)
 - [ProductsStreamingPage](docs/ProductsStreamingPage.md)
 - [ProxyBasicInfo](docs/ProxyBasicInfo.md)
 - [ProxyDetails](docs/ProxyDetails.md)
 - [Quantity](docs/Quantity.md)
 - [RatingOverall](docs/RatingOverall.md)
 - [RealDocumentDetails](docs/RealDocumentDetails.md)
 - [RecipientDomain](docs/RecipientDomain.md)
 - [Redirect](docs/Redirect.md)
 - [Report](docs/Report.md)
 - [ReportAttachment](docs/ReportAttachment.md)
 - [ReportContent](docs/ReportContent.md)
 - [ReportLocation](docs/ReportLocation.md)
 - [ReportResponseStream](docs/ReportResponseStream.md)
 - [ReportType](docs/ReportType.md)
 - [ReportingStatus](docs/ReportingStatus.md)
 - [ReportsVictimResponse](docs/ReportsVictimResponse.md)
 - [ResourceInfostealerInfo](docs/ResourceInfostealerInfo.md)
 - [ResourceOtherInfo](docs/ResourceOtherInfo.md)
 - [ResourceProductInfo](docs/ResourceProductInfo.md)
 - [ResourcesStreamingPage](docs/ResourcesStreamingPage.md)
 - [Revocation](docs/Revocation.md)
 - [RiskLevel](docs/RiskLevel.md)
 - [RoomStream](docs/RoomStream.md)
 - [SecurityAssessment](docs/SecurityAssessment.md)
 - [ServerStream](docs/ServerStream.md)
 - [Settings](docs/Settings.md)
 - [ShareSettingsResponse](docs/ShareSettingsResponse.md)
 - [ShippingInfo](docs/ShippingInfo.md)
 - [ShopBasicInfo](docs/ShopBasicInfo.md)
 - [ShopDetails](docs/ShopDetails.md)
 - [SignificantActivity](docs/SignificantActivity.md)
 - [SimplifiedMalwareProfile](docs/SimplifiedMalwareProfile.md)
 - [SourceLink](docs/SourceLink.md)
 - [SourceLinks](docs/SourceLinks.md)
 - [SourcesLinks](docs/SourcesLinks.md)
 - [SourcesResponse](docs/SourcesResponse.md)
 - [SpotReportResponse](docs/SpotReportResponse.md)
 - [SpotReportsResponseStream](docs/SpotReportsResponseStream.md)
 - [StreamingAlertsResponse](docs/StreamingAlertsResponse.md)
 - [StreamingWatcherAlert](docs/StreamingWatcherAlert.md)
 - [SubForumResponse1](docs/SubForumResponse1.md)
 - [SubscriptionType](docs/SubscriptionType.md)
 - [Template](docs/Template.md)
 - [TensionPointResponse](docs/TensionPointResponse.md)
 - [ThreadResponse1](docs/ThreadResponse1.md)
 - [Threat](docs/Threat.md)
 - [ThreatData](docs/ThreatData.md)
 - [ThreatInfo](docs/ThreatInfo.md)
 - [ThreatRating](docs/ThreatRating.md)
 - [TooManyRequestsBody](docs/TooManyRequestsBody.md)
 - [TranslationStatus](docs/TranslationStatus.md)
 - [Trigger](docs/Trigger.md)
 - [Unauthorized](docs/Unauthorized.md)
 - [VendorsStreamingPage](docs/VendorsStreamingPage.md)
 - [VictimInfo](docs/VictimInfo.md)
 - [VictimResponse](docs/VictimResponse.md)
 - [VulnerabilitiesReportDetailsResponse](docs/VulnerabilitiesReportDetailsResponse.md)
 - [VulnerabilitiesReportDetailsResponseStream](docs/VulnerabilitiesReportDetailsResponseStream.md)
 - [VulnerabilitiesReportsResponseStream](docs/VulnerabilitiesReportsResponseStream.md)
 - [VulnerabilityStatus](docs/VulnerabilityStatus.md)
 - [WatcherAlertStatus](docs/WatcherAlertStatus.md)
 - [WatcherGroupType](docs/WatcherGroupType.md)
 - [YaraData](docs/YaraData.md)


<a id="documentation-for-authorization"></a>
## Documentation For Authorization


Authentication schemes defined for the API:
<a id="basicAuth"></a>
### basicAuth

- **Type**: HTTP basic authentication


## Author

<a href="mailto:support@intel471.com">Intel 471 Inc.</a>
