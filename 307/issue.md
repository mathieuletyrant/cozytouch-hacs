# [Enhancement] Improve resilience to temporary Atlantic Cloud outages and HTTP 504 errors

minimicro34 :

## Context

First of all, thanks again for your responsiveness and the improvements made following my previous reports (#246, #248, #270, #273 and #276).

During my monitoring of Cozytouch Cloud, I have observed temporary communication failures with the Atlantic Cloud, including HTTP 504 errors and network timeouts.

These transient failures can affect the availability of multiple entities at once, even though the physical equipment may still be operating normally.

My installation consists of:

- One Atlantic CozyBox (500285)
- Three Atlantic Takao M2 Confort indoor units (models 557, 558 and 559)
- Three Naviclim interfaces
- Home Assistant Core 2026.12.2
- Cozytouch Cloud 2027.1.2b240

## Observed behaviour

One of the messages previously observed in my logs was:

```text
Network error reading the setup view: TimeoutError, forcing reconnect
```

Temporary Cloud communication failures can lead to unavailable entities, followed by recovery when communication is restored.

This is particularly noticeable when several devices depend on the same Cloud account.

While the physical equipment may continue operating normally, Home Assistant temporarily loses visibility into its actual state.

## Existing implementation

I reviewed the current implementation in the 2026.12.5 release, particularly:

[custom_components/cozytouch/magellan/account.py](https://github.com/mathieuletyrant/cozytouch-hacs/blob/2026.12.5/custom_components/cozytouch/magellan/account.py)

I noticed that several useful resilience mechanisms are already implemented:

- HTTP request timeouts (30 seconds for reads and 60 seconds for write requests).
- A 300-second default backoff for HTTP 429 responses.
- Support for numeric `Retry-After` headers.
- A connection lock to prevent concurrent reconnections.
- Explicit handling of failed or unconfirmed write operations.

However, network errors and timeouts while reading the setup view currently set `self.online = False`, forcing a subsequent reconnection.

I could not identify an equivalent progressive backoff specifically for transient HTTP 504 errors or network timeouts in this part of the implementation.

## Suggested improvements

### 1. Retain the last known valid values

During a temporary Cloud communication failure, retain the last successfully retrieved values instead of immediately marking every affected entity as unavailable.

These values should explicitly be considered stale, rather than confirmed current device states.

This would reduce unnecessary interruptions in Home Assistant history and dashboards, as well as unnecessary availability transitions in automations.

Automations requiring fresh data should still have a way to identify stale values.

### 2. Introduce a short availability grace period

A possible approach would be to distinguish three communication states:

| State | Behaviour |
| --- | --- |
| Online | Fresh data, normal operation |
| Degraded | Last known valid values retained, data marked as stale |
| Unavailable | Grace period exceeded without a successful refresh |

A five-minute grace period could be a reasonable starting point, although the exact duration is open to discussion.

The grace period should be based on the time elapsed since the last successful refresh, rather than simply the number of consecutive failures.

Explicit device unavailability reported by Atlantic should remain distinct from a temporary failure to communicate with the Cloud.

Authentication failures should also be handled separately.

If no valid data has been retrieved since startup, entities should remain unavailable rather than exposing unverified values.

A successful refresh should automatically restore normal availability.

### 3. Progressive backoff for transient Cloud errors

The existing HTTP 429 backoff mechanism could potentially be extended or reused for temporary server-side errors and network timeouts.

For example:

| Consecutive failures | Delay before the next attempt |
| --- | ---: |
| 1 | 60 seconds |
| 2 | 120 seconds |
| 3 | 240 seconds |
| 4 or more | 300 seconds |

A small random jitter could also help prevent multiple clients from reconnecting simultaneously.

The failure counter and transient-error backoff should reset after a successful refresh, while respecting any applicable `Retry-After` header and existing rate-limit restrictions.

The goal is to avoid unnecessary requests and repeated authentication attempts while Atlantic's servers are already experiencing difficulties.

Where possible, transient server-side failures could also be distinguished from actual session or authentication failures, avoiding unnecessary re-authentication when the existing token is still valid.

### 4. Additional communication diagnostics

It could also be useful to expose some diagnostic information, such as:

- Last successful Cloud refresh.
- Age of the last valid data.
- Number of consecutive communication failures.
- Current communication status.
- Remaining backoff duration.
- Last communication error.

This would make it easier to distinguish an actual equipment issue from a temporary Cloud outage.

Logging communication state transitions, rather than repeatedly logging identical failures, could also help reduce log noise during extended outages.

## Important: command execution

Read resilience must remain strictly separated from write confirmation.

Retaining the last known values must never imply that a new command has succeeded.

A failed or unconfirmed command should continue to be reported as such, and an ambiguous timeout should not trigger an automatic duplicate write without checking its execution status, where possible.

Similarly, the last known device state should not be presented as confirmation that a requested change has been applied.

The objective is to improve resilience without introducing optimistic or misleading device states.

## Suggested test scenarios

Some possible regression test scenarios could include:

- A single HTTP 504 error followed by a successful refresh.
- A network timeout followed by automatic recovery.
- Several consecutive failures triggering progressive backoff.
- A short Cloud outage within the availability grace period.
- An extended Cloud outage exceeding the grace period.
- Automatic restoration of availability after a successful refresh.
- An explicit device unavailability reported by Atlantic.
- An authentication failure requiring re-authentication.
- An HTTP 429 response with a `Retry-After` header.
- A failed or unconfirmed write during degraded communication.
- Home Assistant startup while the Cloud is unavailable.

## Expected benefits

- Improved resilience during short Atlantic Cloud outages.
- Fewer unnecessary entity availability transitions.
- More consistent Home Assistant history.
- Reduced pressure on Atlantic's API during incidents.
- Fewer unnecessary reconnection and authentication attempts.
- Better visibility into communication failures.
- Automatic recovery when the Cloud becomes available again.
- Preservation of reliable command execution semantics.

## Contribution and testing

I have implemented similar resilience mechanisms in my own Home Assistant integrations, particularly [Legrand Energy](https://github.com/minimicro34/ha-legrand-energy) and [SAURon](https://github.com/minimicro34/ha-sauron), including backoff strategies, grace periods, stale data detection and automatic recovery.

I have also encountered and discussed similar Cloud reliability issues while contributing to [Nespresso Cloud](https://github.com/piitaya/ha-nespresso-cloud), particularly regarding transient HTTP errors, unnecessary reconnections and repetitive logging.

Based on these experiences, I thought a similar approach could also be beneficial for Cozytouch Cloud.

These are suggestions rather than a request for a specific implementation. You obviously know the Atlantic API and its constraints much better than I do.

As a Home Assistant integration developer myself, I would also be happy to contribute a pull request if you think it would be helpful.

However, given your responsiveness to previous reports and the ongoing transition to Cozytouch Cloud, I would rather let you decide how best to integrate these improvements into your architecture, without interfering with your current development work or introducing unnecessary merge conflicts.

I would, of course, be happy to test a future implementation or a dedicated beta on my three Takao units and provide feedback, logs and diagnostics.

Thanks again for your excellent work on this integration!

---

mathieuletyrant :

Funny, I just published https://status.cozytouch.workers.dev because I had a downtime during 9 minutes.
Also we can discus on Discord if you want: https://discord.com/invite/DyVCfaaT9w



---

minimicro34 :

Hi Mathieu,

Thank you for implementing this so quickly!

I've installed Cozytouch Cloud `2027.1.2b307` and performed an initial validation after restarting Home Assistant.

All four devices (one CozyBox and three Takao M2 units) are connected and working normally.

I can confirm that all four Cozytouch connectivity binary sensors now expose the new diagnostic attributes:

- `consecutive_failures: 0`
- `last_error: null`
- `failing_since: null`
- `next_try_in: null`

No new Cozytouch Cloud errors or warnings have appeared in the system log since the restart.

I particularly like the 10-minute grace period, the immediate connectivity status change, and the integration with your new Atlantic Cloud status page.

I'll keep this beta running on my installation and report back after a real Atlantic Cloud outage to validate:

- Session and token preservation.
- Progressive backoff.
- Last known value retention.
- Connectivity sensor state and diagnostic attributes.
- Automatic recovery.
- Outage repair creation and clearance.

The initial validation is successful, but the actual outage recovery behavior remains to be tested.

Thanks again for your responsiveness and for implementing these improvements! 🙂

---

minimicro34 :

Hi Mathieu,

Another successful recovery observed today with 2027.1.4b240:

- 11:03:04 — Atlantic setup view TimeoutError.
- Last values and session retained.
- Retry scheduled after 57 seconds.
- 11:04:08 — Atlantic responding again after 1 failed request over 1 minute and 4 seconds.

Recovery was fully automatic, without any manual intervention or integration reload.

The retry and session retention mechanism is working as expected in this scenario.

Thanks again for your work!

---

minimicro34 :

Hi Mathieu,

A final follow-up to my December 17 report, still running `2027.1.4b240`.

Today, December 30, another Atlantic Cloud outage occurred:

- 11:56:36 — HTTP 500 detected on the Atlantic devices service.
- 11:57:56 — Setup view TimeoutError, with last values and session retained.
- All four connectivity sensors immediately switched to `off`.
- Retry scheduled after 59 seconds.
- 11:59:05 — Automatic recovery after 1 failed request over 1 minute and 8 seconds.
- All four connectivity sensors returned to `on`, with their diagnostic attributes reset.
- All three climate entities retained their previous states throughout the outage.

Recovery occurred without any manual intervention or integration reload.

Combined with the longer outage observed on December 15, I can now confirm:

- Progressive retry backoff.
- Last known value retention.
- Correct 10-minute grace period behavior.
- Connectivity state and diagnostic attributes.
- Automatic recovery after both short and prolonged outages.
- Session retention, as reported by the integration logs.

An outage Repair was also created and disappeared during a subsequent Home Assistant restart. Its automatic clearance without a restart therefore remains to be validated.

Token preservation itself could not be independently verified either.

Overall, the resilience improvements are working very well on my installation.

Thanks again for implementing these improvements! 🙂
