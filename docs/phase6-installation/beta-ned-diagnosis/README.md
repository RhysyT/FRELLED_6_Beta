# NED certificate and asynchronous queue diagnosis — 26 November 2026

The evidence separates two problems: a client certificate-chain validation
obstacle to our earlier tests, and NED accepting asynchronous jobs without
starting them. No production protocol change was indicated by these tests.
Runtime code, retry settings, dependency pins, certificates,
security policies and extension packages were not edited for this investigation.

## `tools/diagnose_ned_tls.py`

The initial default Python HTTPS connection failed with OpenSSL verification
code **20**, "unable to get local issuer certificate". Direct access without a
proxy failed identically, and no proxy was configured.

The same endpoint passed certificate verification using an explicit copy of
the already-installed Certifi CA bundle (2025.04.26), Requests, Windows curl
using Schannel, and Git's OpenSSL client. The server supplied the leaf and its
intermediate certificate. The leaf is valid from **18 November 2026** to
**4 June 2027**, issued by **SSL.com TLS Issuing ECC CA R2**, chaining to
**SSL.com TLS ECC Root CA 2022**. This establishes a current valid chain with
appropriate trusted roots, rather than an expired certificate.

After the native Windows connection, a fresh ordinary Python process succeeded
with its unmodified default HTTPS validation. Its context now includes that
SSL.com root. The sequence is consistent with Windows populating its certificate
chain/root cache during the native connection. We did not capture the original
Windows root-store contents, so the exact cache entry acquired is not proven.
No certificate was manually imported, no package was installed, and verification
was never disabled.

Python loads Windows CA/ROOT certificate stores as described in its
[SSL documentation](https://docs.python.org/3.13/library/ssl.html#ssl.SSLContext.load_default_certs).
Microsoft documents [network retrieval of missing chain certificates](https://learn.microsoft.com/en-us/windows-server/security/authority-information-access-retrieval)
and the [automatic root-update component](https://learn.microsoft.com/en-us/windows/privacy/manage-connections-from-windows-operating-system-components-to-microsoft-services).
These explain why the observed client difference is plausible, without proving
which Windows mechanism acted in this session.

[Initial TLS comparison](tls-initial/report.json),
[subsequent default-Python success](tls-followup/report.json),
[verified server chain](tls-initial/openssl-chain.txt).
The production transport's existing refusal to ignore certificate errors is
retained. No bundled Certifi dependency or automatic curl fallback was added.

## `tools/diagnose_ned_async.py`

With normal HTTPS working, the actual FRELLED `catalogue_services.fetch` route
was exercised on two public, bounded queries around RA 23.4621, Dec 30.6599:

| Radius | Synchronous request | Asynchronous request |
| --- | --- | --- |
| 0.001 degrees | Three rows in about 1.3 seconds | Ten checks, all `QUEUED` |
| 1.5 degrees | Three rows in about 1.3 seconds | Ten checks, all `QUEUED` |

Both use `SELECT TOP 3`, a five-row retrieval budget (submitted `MAXREC=6`) and
a 1 MiB response limit. These are protocol/queue probes, not complete population
or large-catalogue performance tests. The returned job XML records the correct
ADQL, format, row allowance and execution duration, with no start or end time.
Each asynchronous attempt took about 26 seconds including requests and cleanup.
Both known test jobs were deleted through the normal FRELLED cleanup path.

[FRELLED-route report](frelled/report.json),
[small-field job](frelled/small-job.xml),
[large-field job](frelled/large-job.xml).

## `tools/diagnose_ned_curl_job.py`

An independent Windows curl POST used NED's documented parameter style,
`PHASE=RUN`, text output, a 0.01-degree cone from its example, `SELECT TOP 1`,
`MAXREC=2` and execution duration 100 seconds. There was no FRELLED submission
code, redirect handling or canonical-URL rewriting involved. TLS verification
remained enabled. NED returned HTTP 303 and a valid job address.

The first control stayed `QUEUED` for **90 seconds**, with no start time.
Polling requested `Cache-Control: no-cache`; response dates advanced, and full
job documents agreed with the phase endpoint. This was not a reused local
progress message. The control job was deleted and its absence confirmed by
HTTP 404. [Independent control report](curl-control/report.json).

A second, longer control also sent an explicit `PHASE=RUN` POST to its phase
endpoint after 20 seconds, to check whether a second start step was required.
NED accepted that request with another 303 redirect to the same job, which
remained queued for **180 seconds**, still without a start time. Its final
observation and deletion receipts are recorded in
[the explicit-start report](curl-explicit/report.json).

The current [NED TAP guide](https://ned.ipac.caltech.edu/Documents/Guides/Interface/TAP)
still documents POST submission with `PHASE=RUN`, followed by phase polling and
result retrieval. The existing FRELLED implementation follows that procedure.
The [IPAC dashboard](https://dashboard.ipac.caltech.edu/) lists NED as up and its
TAP availability endpoint reports true; neither establishes that the asynchronous
worker is processing jobs.

The observed failure is therefore at the remote queue/execution boundary, not a
certificate rejection, missing run parameter or a FRELLED-only polling failure.
An overloaded queue and an unavailable/stalled worker cannot be distinguished
from these public replies. This is evidence of the service's behaviour during
the recorded interval, not proof of a permanent outage or of every large query
failing. The underlying scheduler cause requires NED-side information.

## Preservation and scope

All outputs are isolated under `../Beta Release Testing/OS1/Jobs/ned-tls/`,
`ned-async/` and `ned-curl/`, through `work_paths`. Expected ordinary paths are
below 240 characters. No Blender GUI, scientific inputs, project assets, image
repository or user preference files were involved. Standard Windows HTTPS may
populate its certificate cache during ordinary validation; no manual trust-store
or policy changes were made. No cleanup beyond the owned remote jobs was performed.
Final verified requests confirmed HTTP 404 for all four owned job phase URLs:
`1795706834312`, `1795706861068`, `1795706937766` and `1795707081371`.

The three diagnostic scripts passed syntax parsing and scoped whitespace checks.
They are Windows diagnostics, not native Linux evidence. No extension or installer
was rebuilt or pushed, and no message was sent to NED.
