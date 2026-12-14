"""What names the integration, and where Atlantic's API is."""

DOMAIN = "cozytouch_cloud"

# The domain before cozytouch_cloud, still the prefix of every unique id so
# that the entities moved across keep theirs. See docs/decisions.md, *A domain
# of its own*.
LEGACY_DOMAIN = "cozytouch"
UNIQUE_ID_PREFIX = LEGACY_DOMAIN

COZYTOUCH_ATLANTIC_API = "https://apis.groupe-atlantic.com"
COZYTOUCH_CLIENT_ID = (
    "Q3RfMUpWeVRtSUxYOEllZkE3YVVOQmpGblpVYToyRWNORHpfZHkzNDJVSnFvMlo3cFNKTnZVdjBh"
)
