# Apache module quick reference

Extract to `/opt`, run `sudo /opt/opentelemetry-webserver-sdk/install.sh`, edit
`conf/opentelemetry_module.conf` (collector + service identity), then add this
to your JBCS Apache configuration:

```apache
Include /opt/opentelemetry-webserver-sdk/conf/opentelemetry_module.conf
```

Run your JBCS `httpd -t`, then restart its service. Load the module only once.
The supplied configuration uses generic example service identities, enables
the additions, traces all routes, uses
**W3C only**, starts Apache as a root using any valid incoming trace ID, injects
Apache's own span context toward
the backend, and separates **Authorization only** from request headers JSON.

Every directive below has the prefix **`ApacheModule`**. Example:
`OtelPropagatorType w3c` means `ApacheModuleOtelPropagatorType w3c`.

| Directive suffix | Value / use |
|---|---|
| `Enabled` | `ON` / `OFF`: tracing. |
| `ServiceName` | Service name; required. |
| `ServiceNamespace` | Service namespace; required. |
| `ServiceInstanceId` | Instance identity; required. |
| `WebserverContext` | `namespace name instance`: shorthand for all three identities. |
| `OtelSpanExporter` | `otlp` or `osstream` (console). |
| `OtelExporterEndpoint` | Collector `host:4317`; required. |
| `OtelExporterHeaders` | `key=value,key2=value2`: collector metadata. |
| `OtelSslEnabled` | `ON` / `OFF`: collector TLS. |
| `OtelSslCertificatePath` | PEM CA bundle path; required with TLS ON. |
| `OtelSpanProcessor` | `batch` or `simple`. |
| `OtelSampler` | `always_on` or `always_off`; other samplers are unimplemented. |
| `OtelPropagatorType` | `w3c`, `b3` (multi-header), `w3c,b3`, or `b3,w3c`. |
| `OtelPropagatorExtract` | `ON`: adopt incoming parent. `OFF`: reuse a valid incoming trace ID as a root, with no parent; otherwise generate an ID. Default `ON`. |
| `OtelPropagatorInject` | `ON` / `OFF`: write the current client-span context to outgoing propagation headers. Default `ON`; OFF preserves incoming headers. |
| `OtelMaxQueueSize` | Integer; accepted but not applied in this version. |
| `OtelScheduledDelayMillis` | Milliseconds; accepted but not applied. |
| `OtelExportTimeoutMillis` | Milliseconds; accepted but not applied. |
| `OtelMaxExportBatchSize` | Integer; accepted but not applied. |
| `ResolveBackends` | `ON` / `OFF`: resolve instrumented backends. |
| `ReportAllInstrumentedModules` | `ON`: instrumented INTERNAL stages plus proxy CLIENT; `OFF`: handler stages plus proxy CLIENT. |
| `TraceAsError` | `ON`: diagnostics at error level; `OFF`: normal trace level. |
| `CaptureRequestHeaders` | `ON` / `OFF`: combined and separated request attributes. |
| `CaptureResponseHeaders` | `ON` / `OFF`: combined and separated response attributes. |
| `CaptureQueryParameters` | `ON` / `OFF`: `url.query` (omitted when OFF). |
| `CaptureRequestBody` | `ON` / `OFF`: request body of traced routes. Default `OFF`. |
| `CaptureResponseBody` | `ON` / `OFF`: response body of traced routes. Default `OFF`. |
| `CaptureBodyContentTypes` | Comma-separated content types eligible in both directions. Default `application/json`; a new list replaces it; `""` allows none. |
| `SeparateRequestHeaders` | Comma-separated names; default empty; `""` clears. |
| `SeparateResponseHeaders` | Comma-separated names; default empty; `""` clears. |
| `ServerSpanTarget` | Static SERVER name target; default automatic routing rule; `""` forces method-only. |
| `ClientSpanTarget` | Static CLIENT name target; default automatic proxy rule; `""` forces method-only. |
| `TraceRoutes` | Comma-separated paths and all descendants; trailing slashes allowed. Omit or use `/` for all routes. |
| `SegmentType` | `FIRST`, `LAST`, `CUSTOM`; bypassed by Apache's configured HTTP name. |
| `SegmentParameter` | Segment count or indexes; also bypassed for Apache root names. |
| `MaskCookie` | `ON` / `OFF`; legacy setting, currently unused. |
| `CookieMatchPattern` | Cookie pattern; currently unused. |
| `MaskSmUser` | `ON` / `OFF`; currently unused. |
| `Delimiter` | URL-segment separator; currently unused. |
| `Segment` | Comma-separated URL segments; currently unused. |
| `Matchfilter` | URL filter type; currently unused. |
| `Matchpattern` | URL filter pattern; currently unused. |

Propagation extraction and injection are independent of header capture and of
each other. Extract OFF reuses a valid trace ID from the configured propagator
without adopting its parent span, sampling flags or vendor tracestate. With no
valid incoming context it generates an ID normally. Inject OFF leaves incoming headers
unchanged, so Apache may still forward them to a proxy backend. It does not
strip them. Inject ON replaces incoming W3C/B3 trace-context headers with the
selected propagator's current context. Stale `tracestate` and alternate formats
are removed; ordinary application headers remain. With Extract OFF / Inject ON,
only Apache's own span context reaches the backend. Neither
switch disables local spans. Both switches accept only ON/OFF and inherit into
directory/location configurations. No custom parent-span header is generated
by Apache.

For HTTP(S) proxy requests, Apache reasserts the intended client context at
mod_proxy's final header step, after earlier proxy hooks. With `TraceAsError ON`,
the Apache error log includes `proxy egress context` and any changed
`traceparent` it restored. These entries show headers immediately before proxy
serialization; an agent intercepting the network/TLS write can still change
them afterward. Avoid competing APM tools owning the same outgoing context.

For a proxy backend such as Kong, outgoing `traceparent` identifies an Apache
client span. The supplied example uses Extract OFF and Inject ON: Apache starts
a root span with the incoming trace ID (or generates one) and the backend can
become its child. With Extract ON instead,
that client span belongs to the trace received by
Apache; the backend should extract it and use its span ID as its parent. The
custom `Parent_Span_Id` field is not part of W3C propagation.
With extraction OFF, Apache's main span and outgoing `traceparent` share the
trace ID; the outgoing span ID identifies its client span. The Apache root has
`parent_span_id=0000000000000000` and its own new span ID. Captured request
header attributes still show the incoming parent's span ID. Other roots already
exported by Dynatrace can coexist in that trace; this does not replace them or
make Apache the sole trace owner in Grafana.

Every traced response includes exactly one `x-trace-id` containing the current
Apache trace ID, including errors and when injection or header capture is OFF.
An upstream `x-trace-id` is replaced. Disabled/excluded requests have no Apache
trace ID to return.

Header lists match case-insensitively; quote lists containing spaces. Listed
headers move out of combined JSON into standard `http.request.header.<lowercase>`
or `http.response.header.<lowercase>` attributes: one value is a plain string; repeated values use string arrays. This single-value display intentionally differs from the
OpenTelemetry header convention, which specifies arrays for all values.
Missing headers produce no attribute. Lists replace inherited lists; both
lists default to empty. Only listed headers get separate header attributes.
Unselected headers remain in custom `http.request.headers` and
`http.response.headers` JSON strings. Capture OFF suppresses both forms
without disabling propagation or `x-trace-id`.

Body capture records `http.request.body.content` and
`http.response.body.content` on the SERVER span, only for routes allowed by
`TraceRoutes` and only when that body's `Content-Type` is listed. Matching is
exact and case-insensitive, ignoring parameters such as `; charset=utf-8`:
`application/json` does not include `application/problem+json`.

```apache
ApacheModuleTraceRoutes /api
ApacheModuleCaptureRequestBody ON
ApacheModuleCaptureResponseBody ON
ApacheModuleCaptureBodyContentTypes application/json,application/xml
```

Only the first 16 KiB of each body is kept; a longer body is cut there, so its
captured JSON is incomplete. Traffic is never altered or limited. Bodies are stored **unmasked**, so
passwords, tokens and personal data in them reach the trace backend. Bodies
Apache never reads, empty bodies and HEAD responses add no attribute. Invalid
UTF-8 bytes are replaced. Compressed bodies are skipped, except when Apache does
the compression itself (`SetOutputFilter DEFLATE`) or decodes the request
(`SetInputFilter DEFLATE`). When a proxied backend compresses its responses, use
`RequestHeader unset Accept-Encoding` or `SetOutputFilter INFLATE;DEFLATE` to
make them readable. Large bodies at high request rates can push an export batch
over the collector's gRPC message limit (4 MiB by default), losing that batch.

HTTP span semantics follow the [OpenTelemetry HTTP conventions](https://opentelemetry.io/docs/specs/semconv/http/http-spans/).
Apache's incoming span is SERVER. HTTP names are `METHOD configured-target`.
Static `ProxyPass` prefixes and `<Location>` mappings produce names such as
`GET /api/{path}` (SERVER) and `GET backend.example/v1/{path}` (CLIENT).
`ProxyPassMatch` simple captures become `{param1}` or `{path}`; more complex
patterns retain the bounded configured pattern. Apache's winning mapping is
verified against its resolved proxy destination; request IDs and query values
never become name targets. Native mapping order and Location overrides apply.

For complex rewrites or application-specific templates, set static labels in
server, VirtualHost or Location configuration:

```apache
<Location /api/>
    ApacheModuleServerSpanTarget /api/{path}
    ApacheModuleClientSpanTarget backend.example/v1/{path}
</Location>
```

These labels are literal; no request-variable interpolation occurs. Omitted
labels use automatic proxy matching; `""` explicitly restores method-only names
and overrides inherited labels. Unmatched, unsupported dynamic mappings and
non-proxy requests use the method alone unless a label is configured. Unknown
methods use `HTTP`. Existing attributes remain unchanged; these naming controls
add no `http.route` or `url.template` attributes.
 `OTEL_INSTRUMENTATION_HTTP_KNOWN_METHODS`
can override the known-method list using comma-separated, case-sensitive names.

The SERVER span records these standard fields when available:

```text
http.request.method
http.request.method_original    # only for an unknown/noncanonical method
http.response.status_code
url.path
url.query                     # raw query string; omitted when capture is OFF
url.scheme
server.address
server.port
network.protocol.version
client.address
network.peer.address
network.peer.port
user_agent.original
error.type                    # HTTP 5xx or an observed connection failure
```

Your custom `http.request.headers` / `http.response.headers` pretty JSON and
explicitly selected `http.request.header.*` / `http.response.header.*` fields
stay on the SERVER span. Capture controls affect these custom/selected fields;
standard User-Agent and network attributes remain independent.

The actual `mod_proxy` HTTP(S) handler is wrapped once as a CLIENT span named
with the method and configured proxy target when available. This reuses the proxy operation, without an overlapping
extra span. It starts immediately before the actual handler callback and ends
after it returns. Its attributes are:

```text
http.request.method
http.request.method_original    # only when necessary
server.address                # backend hostname/IP
server.port                   # backend port
url.full                      # complete backend URL
http.response.status_code     # only when a backend response was received
network.protocol.version      # outgoing HTTP/1.x request version when observed
network.peer.address          # actual connected backend IP, when exposed
network.peer.port             # actual connected port, when exposed
error.type                    # backend HTTP 4xx/5xx, timeout or proxy_error
```

The CLIENT span is a child of the SERVER span and supplies the outgoing
propagation context, so an instrumented backend can become its child. Backend
status comes from `proxy-status`; Apache-generated failures do not invent a
backend status. Successful 1xx/2xx/3xx responses leave status UNSET unless an
observed failure was retained. Backend 4xx marks only CLIENT ERROR; SERVER
stays UNSET. Backend 5xx, Apache's final 5xx response and observed internal
request failures mark SERVER ERROR. Backend 5xx and INTERNAL failures remain
recorded even if a later handler recovers to HTTP 200 or 4xx. A CLIENT transport
failure marks CLIENT ERROR; Apache's generated 5xx also marks SERVER ERROR.

Other instrumented Apache stages are INTERNAL spans, with module/stage names
and no copied HTTP attributes. A new transition to HTTP 5xx observed while an
INTERNAL stage is active marks that stage ERROR and retains the failure for
SERVER. Already-existing backend errors do not mark later INTERNAL stages.
Failed spans include `error.type`; successful stages stay UNSET.
`ReportAllInstrumentedModules OFF` still records the real proxy CLIENT span.
No `http.upstream.*` or `http.proxy.*` aliases are emitted.

Port/status attributes are integers. Query strings are not decoded into JSON.
`url.full` redacts URL credentials. Identifiable `X-Amz-Signature`,
`X-Amz-Credential`, `X-Amz-Security-Token`, `sig` and `X-Goog-Signature` query
values are replaced by `REDACTED` in URL attributes; actual traffic is unchanged.
Custom captured header values retain the requested raw behavior.

Automatic CLIENT names use that same logical backend hostname, followed by
the configured path template, e.g. `GET backend.example/v1/{path}`. Ports are
kept in `server.port` and `url.full`, not the automatic span name. A configured
DNS target retains its hostname; an IP target uses a changed Host override
when available. Otherwise the IP is the fallback. Explicit `ClientSpanTarget`
labels remain literal and take precedence.

For IP proxy targets, a changed `RequestHeader set Host` hostname identifies
the logical backend in the trace. Explicit Host ports win, otherwise the target
port is retained. Configured DNS names stay intact; an IP-only configuration
keeps its IP without guessing via reverse DNS. Connected IP/port are recorded
separately when Apache exposes them. Paths are not joined or normalized.

When stripping `/api`, match slashes on both sides of your proxy mapping:
`ProxyPass /api/ https://backend.example/` forwards
`/api/items/123` as `/items/123`. A mapping from `/api` to a
backend ending in `/` can create `//` in the actual backend request.
For a server/vhost RewriteRule, use
`RewriteRule ^/api(/.*)$ https://backend.example$1 [P,L]`: the capture
already starts with `/`, so do not add another slash before `$1`.
