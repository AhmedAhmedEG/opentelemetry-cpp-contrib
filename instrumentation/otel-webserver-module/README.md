# otel-webserver-module

The OTEL webserver module comprises of both Apache and Nginx instrumentation.

## Apache Webserver Module

The Apache Module enables tracing of incoming requests to the server by injecting instrumentation into the Apache server at runtime. Along with the above mentioned capability, the Apache web server module has capabilities to capture the response time of many modules (including mod_proxy) involved in an incoming request, thereby including the hierarchical time consumption by each module.

### Module wise Monitoring

Monitoring individual modules is crucial to the instrumentation of Apache web server. As the HTTP request flows through individual modules, delay in execution or errors might occur at any of the modules involved in the request. To identify the root cause of any delay or errors in request processing, module wise information (such as response time of individual modules) would enhance the debuggability of the Apache web server.

#### Some of the Modules monitored by Apache Module
| Some of the use cases handled by Apache Module | Module used |
| ---------------------------------------------- | ----------- |
| Monitor each module in the login phase         | mod_sso     |
| Monitor php application running on the same machine | mod_php|
| Monitor requests to remote server              | mod_dav     |
| Monitor reverse proxy requests                 | mod_proxy   |
| Monitor the reverse proxy load balancer        | mod_proxy_balancer |

### Third Party Dependencies

| Library                                        | Present Version |
| ---------------------------------------------- | -----------     |
| Apache-log4cxx                                 | 0.11.0          |
| Apr                                            | 1.7.0           |
| Apr-util                                       | 1.6.1           |
| Expat                                          | 2.3.0           |
| Boost                                          | 1.75.0          |
| Opentelemetry - C++ SDK                        | 1.2.0      |
| Googletest                                     | 1.10.0          |

*There are some libraries which are just used to generate Apache Header files

| Library                                        | Present Version |
| ---------------------------------------------- | -----------     |
| Httpd                                          | 2.4.23, 2.2.31          |
| Apr                                            | 1.7.0           |
| Apr-util                                       | 1.6.1           |

### Configuration
| Configuration Directives                       |  Default Values |  Remarks                                   |
| ---------------------------------------------- | --------------- | ------------------------------------------ |
|*ApacheModuleEnabled*                           | ON              | OPTIONAL: Needed for instrumenting Apache Webserver |
|*ApacheModuleOtelSpanExporter*                 | otlp             | OPTIONAL: `otlp` or `osstream` (console). |
|*ApacheModuleOtelExporterEndpoint*              |                 | REQUIRED: Collector `host:4317`. |
|*ApacheModuleOtelSpanProcessor*                 | batch           | OPTIONAL: Specify the processor to select to. Supported values are "simple" and "batch".|
|*ApacheModuleOtelSampler*                       | always_on       | OPTIONAL: `always_on` or `always_off`. |
|*ApacheModuleOtelPropagatorType*                 | w3c             | OPTIONAL: `w3c`, `b3`, `w3c,b3`, or `b3,w3c`. |
|*ApacheModuleOtelPropagatorExtract*              | ON              | ON adopts the incoming parent. OFF reuses a valid incoming trace ID as a root with no parent; absent/invalid context generates an ID. |
|*ApacheModuleOtelPropagatorInject*               | ON              | OPTIONAL: Write current context to outgoing request headers. OFF preserves incoming headers; it does not strip them. |
|*ApacheModuleTraceRoutes*                       | empty           | OPTIONAL: Comma-separated paths and all descendants. Trailing slashes accepted; omit or use `/` for all routes. |
|*ApacheModuleCaptureRequestHeaders*             | ON              | OPTIONAL: Record request headers. |
|*ApacheModuleCaptureResponseHeaders*            | ON              | OPTIONAL: Record response headers. |
|*ApacheModuleCaptureQueryParameters*            | ON              | OPTIONAL: Record the query string in `url.query`. |
|*ApacheModuleSeparateRequestHeaders*            | empty           | OPTIONAL: Comma-separated request headers that get their own attributes. |
|*ApacheModuleSeparateResponseHeaders*           | empty           | OPTIONAL: Comma-separated response headers that get their own attributes. |
|*ApacheModuleCaptureRequestBody*                | OFF             | OPTIONAL: Record request bodies of traced routes, unmasked, up to 16 KiB. |
|*ApacheModuleCaptureResponseBody*               | OFF             | OPTIONAL: Record response bodies of traced routes, unmasked, up to 16 KiB. |
|*ApacheModuleCaptureBodyContentTypes*           | application/json | OPTIONAL: Comma-separated content types eligible for body capture, in both directions. |
|*ApacheModuleServerSpanTarget*                  | automatic       | OPTIONAL: Literal SERVER span name target; `""` forces method-only names. |
|*ApacheModuleClientSpanTarget*                  | automatic       | OPTIONAL: Literal CLIENT span name target; `""` forces method-only names. |
|*ApacheModuleOtelMaxQueueSize*                  | 2048            | Accepted; overrides currently not applied (SDK defaults used). |
|*ApacheModuleOtelScheduledDelayMillis*          | 5000            | Accepted; overrides currently not applied. |
|*ApacheModuleOtelExportTimeoutMillis*           | 30000           | Accepted; overrides currently not applied. |
|*ApacheModuleOtelMaxExportBatchSize*            | 512             | Accepted; overrides currently not applied. |
|*ApacheModuleServiceName*                       |                 | REQUIRED: Logical name of the service |
|*ApacheModuleServiceNamespace*                  |                 | REQUIRED: A namespace for the ServiceName |
|*ApacheModuleServiceInstanceId*                 |                 | REQUIRED: The string ID of the service instance |
|*ApacheModuleTraceAsError*                      |                 | OPTIONAL: Trace level for logging to Apache log|
|*ApacheModuleWebserverContext*                  |                 | OPTIONAL: Takes 3 values(space-seperated) ServiceName, ServiceNamespace and ServiceInstanceId|
|*ApacheModuleSegmentType*                       |                 | OPTIONAL: Specify the string (FIRST/LAST/CUSTOM) to be filtered for Span Name Creation|
|*ApacheModuleSegmentParameter*                  |                 | OPTIONAL: Specify the segment count or segment numbers that you want to display for Span Creation|
|*ApacheModuleOtelExporterHeaders*               |                 | OPTIONAL: OTEL Exporter header info or Metadata like API key for OTLP endpoint. a list of key value pairs, and these are expected to be represented in a format matching to the W3C Correlation-Context, except that additional semi-colon delimited metadata is not supported, i.e.: key1=value1,key2=value2. |

See [opentelemetry_module.conf](opentelemetry_module.conf) for the complete example
and [README-apache.md](README-apache.md) for all 42 Apache directives. The archive
ships the quick reference as `README.md` and the example under `conf/`.

The generic example traces all routes. To restrict it, set
`ApacheModuleTraceRoutes /api`: this includes every descendant (for example
`/api/items/123`, but not `/api-other`). Matching is case-sensitive and ignores
query strings. Trailing slashes are accepted. Lists replace inherited lists.

Propagation switches are independent of header capture and do not disable local
spans. The example selects W3C only, with Extract OFF and Inject ON: Apache
reuses a valid incoming trace ID, creates its own root with no incoming parent,
and injects its client-span
context toward the backend. Inject OFF stops
the module from overwriting headers; Apache can still forward an incoming
`traceparent` to a proxy backend. Inject ON replaces incoming W3C/B3 context
headers with the configured propagator's current context, removing stale
`tracestate` and alternate propagation formats. Ordinary application headers
remain. Apache generates no custom parent-span header.

Every traced response includes `x-trace-id` with Apache's current trace ID,
including errors and with propagation injection OFF. Upstream values are replaced.
Span attributes use current HTTP semantic names without legacy aliases. See
[the quick reference](README-apache.md) for the complete attribute mapping.
Apache's incoming span is SERVER and local module/stage spans are INTERNAL.
The actual HTTP(S) mod_proxy handler is one CLIENT span, directly parented to
the SERVER span. Backend information uses standard `server.address`,
`server.port`, `url.full`, `http.response.status_code` and available connection
attributes on that CLIENT span. Its active context is propagated downstream.
HTTP names combine the method with a bounded configured routing target, e.g.
`GET /api/{path}` and `GET backend.example/v1/{path}`. Automatic CLIENT names
use the logical backend hostname (including Host overrides for IP targets),
with IP fallback and no port; port attributes and URLs remain intact. Static ProxyPass,
Location and ProxyPassMatch mappings are recognized automatically.
`ApacheModuleServerSpanTarget` / `ApacheModuleClientSpanTarget` supply literal
labels for complex rewrites; `""` forces method-only names. Unmatched routes
fall back to the method. Attributes remain unchanged; raw paths stay in
`url.path` / `url.full`. No custom upstream aliases are emitted. See the quick reference
for status rules, URL sanitization, attributes and the retained custom headers.

With extraction OFF, Apache reuses the valid incoming trace ID but creates a
fresh root span (`parent_span_id=0000000000000000`). Its outgoing `traceparent`
uses that trace ID and its client span's ID. Incoming parent ID, sampling flags
and vendor tracestate are not adopted. With absent/invalid context an ID is
generated normally. Existing roots from other instrumentation can coexist in
the trace; Apache cannot replace them or guarantee Grafana selects it as owner.

HTTP(S) proxy headers are reasserted at mod_proxy's final header step. Apache's
error log records `proxy egress context` (traceparent/tracestate) and reports
restored changes when `ApacheModuleTraceAsError ON` is used. This identifies
changes before proxy serialization; another agent intercepting network/TLS
writes can still change headers later.

#### Capture request and response bodies

```apache
ApacheModuleTraceRoutes /api
ApacheModuleCaptureRequestBody ON
ApacheModuleCaptureResponseBody ON
ApacheModuleCaptureBodyContentTypes application/json,application/xml
```

Records `http.request.body.content` and `http.response.body.content` on the
SERVER span. Both switches are OFF by default. Only routes allowed by
`ApacheModuleTraceRoutes` are captured, and only bodies whose own `Content-Type`
is listed; a configured list replaces the `application/json` default.

Each body is cut at 16 KiB in the same attribute, with no extra marker. Client
and backend traffic is never changed. Bodies are stored **unmasked**, so
passwords, tokens and personal data in them reach the trace backend. Compressed
bodies are skipped unless Apache itself does the compression or decoding. See
[the quick reference](README-apache.md) for the details.

#### Separate request and response header attributes

Use these independent directives to move selected headers out of the combined
`http.request.headers` or `http.response.headers` JSON string:

```apache
ApacheModuleSeparateRequestHeaders Authorization,X-Request-ID
ApacheModuleSeparateResponseHeaders Set-Cookie,X-Response-ID
```

The example produces `http.request.header.authorization`,
`http.request.header.x-request-id`, `http.response.header.set-cookie`, and
`http.response.header.x-response-id`. These headers are excluded from the
combined JSON. Only headers selected by these directives get their own header
attributes. Other captured headers remain solely in the combined JSON; Apache
never automatically splits unselected headers into attributes.

Lists are comma-separated, case-insensitive, and ignore surrounding whitespace
and duplicate names. Quote the argument when it contains spaces. Attribute
suffixes are lowercase. A single value is a plain string for direct display in Grafana. Repeated values
remain string arrays; a comma inside one header value is not split. Headers absent
from the request or response do not create an attribute.

Both lists default to empty: no headers are separated unless configured.
The example configuration explicitly selects `Authorization`. Each directive replaces its
inherited list; use `ApacheModuleSeparateRequestHeaders ""` or
`ApacheModuleSeparateResponseHeaders ""` to put all captured headers back in
the combined JSON. `ApacheModuleCaptureRequestHeaders OFF` and
`ApacheModuleCaptureResponseHeaders OFF` suppress both combined and separated
attributes in their respective direction. Trace-context propagation remains
active when header capture is disabled.

### Build and Installation
#### Prerequisites
- Docker Desktop should be installed on the system

#### Platform Supported
- The build is supported for **x86-64** platforms.
- OS support: **Almalinux8, ubuntu22.04**.

> **Note:** CentOS 7 support was removed; CentOS 7 reached end-of-life and CentOS Linux is
> discontinued. Use the **Almalinux8** image, which produces the same
> `opentelemetry-webserver-sdk-x64-linux.tgz` artifact.

#### Automatic build and Installation

We will use Docker to run the Module. First, it is to be made sure that the Docker is up and running. 
Then execute the following commands -:
```
docker-compose --profile default build
docker-compose --profile default up
```
Alternatively, replace the value of *profile* from **'default'** to **'almalinux8'** or **'ubuntu22.04'** to build in respective supported platforms.

This would start the container alongwith the Opentelemetry Collector and Zipkin. You can check the traces on Zipkin dashboard by checking the port number of Zipkin using ```docker ps``` command. Multiple requests can be sent using the browser.

#### Manual build and Installation

The artifact can be either downloaded or built manually.

##### Generate the artifact manually

We will use Docker to run the Module. First, it is to be made sure that the Docker is up and running. 
Then execute the following commands -:
```
docker-compose --profile default build
docker-compose --profile default up
```
Next, login into the Docker container. 
After going inside the container run the following commands ```cd \otel-webserver-module```. After making code changes the build and installation can be done by running ```./install.sh```.

The build file can be copied at a suitable location in User's system by running the command ```docker cp <container_name>:/otel-webserver-module/build/opentelemetry-webserver-sdk-x64-linux.tgz  <desired_location>```.

##### Download the artifact

The artifact can also be downloaded from either of below links
- [Releases](https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases) - Make sure to download from releases/tags having ```webserver/vXX.XX.XX``` e.g [webserver/v1.0.0](https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/tag/webserver%2Fv1.0.0)
- [GitHub Actions](https://github.com/open-telemetry/opentelemetry-cpp-contrib/actions/workflows/webserver.yml) - Click on any top successful workflow runs on main branch and the artifact would be available for download.

##### Installation Steps

The installation steps can be referred from [instrument-apache-httpd-server](https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/#installing-opentelemetry-module-in-target-system).
Please ignore the initial steps which talks about generating the artifact locally.

## Nginx Webserver Module

Similar to Apache, Nginx Webserver Module also enables tracing of incoming requests to the server by injecting instrumentation into the Nginx server at runtime. It also captures the response time of the individual modules involved in the request processing.

### Module Wise Monitoring

Currently, Nginx Webserver module monitores some fixed set of modules, which gets involved in the request processing. Following are the set of modules monitored:
* ngx_http_realip_module
* ngx_http_rewrite_module
* ngx_http_limit_conn_module
* ngx_http_limit_req_module
* ngx_http_auth_request_module
* ngx_http_auth_basic_module
* ngx_http_access_module
* ngx_http_static_module
* ngx_http_gzip_static_module
* ngx_http_dav_module
* ngx_http_autoindex_module
* ngx_http_index_module
* ngx_http_random_index_module
* ngx_http_try_files_module
* ngx_http_mirror_module

### Third Party Dependencies

| Library                                        | Present Version |
| ---------------------------------------------- | -----------     |
| Apache-log4cxx                                 | 0.11.0          |
| Apr                                            | 1.7.0           |
| Apr-util                                       | 1.6.1           |
| Expat                                          | 2.3.0           |
| Boost                                          | 1.75.0          |
| Opentelemetry - C++ SDK                        | 1.2.0           |
| Googletest                                     | 1.10.0          |
| Pcre                                           | 8.44            |

*There are some libraries which are just used to generate Apache Header files

| Library                                        | Present Version |
| ---------------------------------------------- | -----------     |
| Nginx                                          | 1.26.0, 1.25.5          |
| Apr                                            | 1.7.0           |
| Apr-util                                       | 1.6.1           |

### Configuration
| Configuration Directives                       |  Default Values |  Remarks                                   |
| ---------------------------------------------- | --------------- | ------------------------------------------ |
|*NginxModuleEnabled*                           | ON              | OPTIONAL: Needed for instrumenting Nginx Webserver |
|*NginxModuleOtelSpanExporter*                 | otlp             | OPTIONAL: Specify the span exporter to be used. Supported values are "otlp" and "ostream". All other supported values would be added in future. |
|*NginxModuleOtelExporterEndpoint:*             |                 | REQUIRED: The endpoint otel exporter exports to. Example "docker.for.mac.localhost:4317" |
|*NginxModuleOtelSpanProcessor*                 | batch           | OPTIONAL: Specify the processor to select to. Supported values are "simple" and "batch".|
|*NginxModuleOtelSampler*                       | AlwaysOn        | OPTIONAL: Supported values are "AlwaysOn" and "AlwaysOff" |
|*NginxModuleOtelMaxQueueSize*                  | 2048            | OPTIONAL: The maximum queue size. After the size is reached spans are dropped|
|*NginxModuleOtelScheduledDelayMillis*          | 5000            | OPTIONAL: The delay interval in milliseconds between two consecutive exports|
|*NginxModuleOtelExportTimeoutMillis*           | 30000           | OPTIONAL: How long the export can run in milliseconds before it is cancelled|
|*NginxModuleOtelMaxExportBatchSize*            | 512             | OPTIONAL: The maximum batch size of every export. It must be smaller or equal to maxQueueSize |
|*NginxModuleServiceName*                       |                 | REQUIRED: Logical name of the service |
|*NginxModuleServiceNamespace*                  |                 | REQUIRED: A namespace for the ServiceName |
|*NginxModuleServiceInstanceId*                 |                 | REQUIRED: The string ID of the service instance |
|*NginxModuleTraceAsError*                      |                 | OPTIONAL: Trace level for logging to Apache log|
|*NginxModuleWebserverContext*                  |                 | OPTIONAL: Takes 3 values(space-seperated) ServiceName, ServiceNamespace and ServiceInstanceId|
|*NginxModuleSegmentType*                       |                 | OPTIONAL: Specify the string (FIRST/LAST/CUSTOM) to be filtered for Span Name Creation|
|*NginxModuleSegmentParameter*                  |                 | OPTIONAL: Specify the segment count or segment numbers that you want to display for Span Creation|
|*NginxModuleRequestHeaders*                    |                 | OPTIONAL: Specify the request headers to be captured in the span attributes. The headers are Case-Sensitive and should be comma-separated. e.g.```NginxModuleRequestHeaders               Accept-Charset,Accept-Encoding,User-Agent;```|
|*NginxModuleResponseHeaders*                   |                  | OPTIONAL: Specify the response headers to be captured in the span attributes. The headers are Case-Sensitive and should be comma-separated. e.g.```NginxModuleResponseHeaders                  Content-Length,Content-Type;```|
|*NginxModuleOtelExporterOtlpHeaders*           |                  | OPTIONAL: OTEL exporter headers like Meta data related exposrted end point. a list of key value pairs, and these are expected to be represented in a format matching to the W3C Correlation-Context, except that additional semi-colon delimited metadata is not supported, i.e.: key1=value1,key2=value2.|
|*NginxModuleTrustIncomingSpans*           | ON               | OPTIONAL: Specify if you want to correlate Nginx instrumented traces and spans with incoming requests.|
|*NginxModuleAttributes*           |                | OPTIONAL: Can be used to pass additionalccustom attributes to the span, nginx variables are also supported. All elements must be separated by a space, and different attribute key value pairs must be separated by a comma( even the comma needs to be separated by space). e.g. ```NginxModuleAttributes     Key1 Value1 , Key2 $request_uri;``` |
|*NginxModuleIgnorePaths*           |               | OPTIONAL: Request URIs matching the Regex will not be monitored. Multiple space separated Regex can be provided( `'\'` symbol needs to be used carefully, Nginx treats `'\'` as a escape sequence, thus if the Regex sequence contains a `'\'`, it need to be replaced by `'\\'`, likewise if sequence contains `'\\'`, it need to be written as `'\\\\'` e.g. `.*\.html` -> `.*\\.html` ) e.g. ```NginxModuleIgnorePaths               .*\\.html /test_.*;```|
|*NginxModulePropagatorType*                   | w3c                 | OPTIONAL: Specify the Propagator used by the instrumentation (W3C and B3 propagators available). e.g.```NginxModulePropagatorType                  b3;```|
|*NginxModuleOperationName*                   |                 | OPTIONAL: Specify the operation name (span name) for any specific endpoint.  e.g.```NginxModuleOperationName                  My_Backend;```|

#### Other Configurations

- Nginx variables related to traceing info - $opentelemetry_trace_id , $opentelemetry_span_id $opentelemetry_context_traceparent , $opentelemetry_context_b3

### Build and Installation
#### Prerequisites
- Docker Desktop should be installed on the system

#### Platform Supported
- Supports both stable(1.26.0) and mainline(1.25.5).
- Earlier support of v1.18.0 is deprecated.
- The build is supported for **x86-64** platforms.
- OS support: **Almalinux8, ubuntu22.04**.

> **Note:** CentOS 7 support was removed; CentOS 7 reached end-of-life and CentOS Linux is
> discontinued. Use the **Almalinux8** image, which produces the same
> `opentelemetry-webserver-sdk-x64-linux.tgz` artifact.

#### Automatic build and Installation

We will use Docker to run the Module. First, it is to be made sure that the Docker is up and running.
Then execute the following commands -:
```
docker-compose --profile almalinux8_nginx build
docker-compose --profile almalinux8_nginx up
```
Alternatively, replace **'almalinux8_nginx'** with **'ubuntu22.04_nginx'** to build in respective supported platforms.

This would start the container alongwith the Opentelemetry Collector and Zipkin. You can check the traces on Zipkin dashboard by checking the port number of Zipkin using ```docker ps``` command. Multiple requests can be sent using the browser.

#### Manual build and Installation

The artifact can be either downloaded or built manually.

##### Generate the artifact manually
We will use Docker to build the artifact. First, it is to be made sure that the Docker is up and running.
Then execute the following commands -:
```
docker-compose --profile almalinux8_nginx build
docker-compose --profile almalinux8_nginx up
```
Next, login into the Docker container.
After going inside the container run the following commands
```
cd /otel-webserver-module
./gradlew assembleWebServerModule
```
The above command builds the aritifact and the same is located at ```/otel-webserver-module/build```.

The build file can be copied at a suitable location in User's system by running the command ```docker cp <container_name>:/otel-webserver-module/build/opentelemetry-webserver-sdk-x64-linux.tgz  <desired_location>```.

##### Download the artifact

The artifact can also be downloaded from either of below links
- [Releases](https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases) - Make sure to download from releases/tags having ```webserver/vXX.XX.XX``` e.g [webserver/v1.0.0](https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/tag/webserver%2Fv1.0.0)
- [GitHub Actions](https://github.com/open-telemetry/opentelemetry-cpp-contrib/actions/workflows/webserver.yml) - Click on any top successful workflow runs on main branch and the artifact would be available for download.

##### Installation Steps

In order to install, untar the artifact to /opt directory.
```
tar -xf opentelemetry-webserver-sdk-x64-linux.tgz -C /opt
cd /opt/opentelemetry-webserver-sdk/
./install.sh
```
Copy the ```conf/nginx/opentelemetry_module.conf``` to /opt/.
Make sure to edit the directives values according to your need e.g NginxModuleOtelExporterEndpoint should point to collector url.
Edit the nginx.conf to provide the reference to opentelemetry_module.conf and shared library.
Please mind the order and location of the below entries by referring to ```conf/nginx/nginx.conf```.
```
load_module /opt/opentelemetry-webserver-sdk/WebServerModule/Nginx/<nginx-version>/ngx_http_opentelemetry_module.so;
include /opt/opentelemetry_module.conf;
```

Before running Nginx webserver, make sure to update LD_LIBRARY_PATH to pick up opentelemetry dependencies.
```
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/opt/opentelemetry-webserver-sdk/sdk_lib/lib
```

### Usability of the downloaded artifact
The downloaded artifact from [Release/Tag](https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases) or [GitHub Actions](https://github.com/open-telemetry/opentelemetry-cpp-contrib/actions/workflows/webserver.yml) is built on Almalinux8. This contains shared libraries for both apache and nginx instrumentation. The shared libraries can be located at ```WebServerModule/Apache``` or ```WebServerModule/Nginx``` for respective webservers. But, the common libraries, related to opentelemetry, are located at ```sdk_lib/lib/``` which are used by both apache and nginx instrumentation.

Currently, artifact is generated on x86-64 is published.
**Therefore, the artifact should work on any linux distribution running on x86-64 plarform and having glibc version >= 2.17.**

## Running Tests
### Unit tests
```
docker build --platform linux/amd64 -t otel-webserver-module -f docker/almalinux8/Dockerfile .
docker run --rm --platform linux/amd64 -w /otel-webserver-module otel-webserver-module ./gradlew runUnitTest
```

The other supported images work the same way — swap the ```-f``` path. Only ubuntu22.04 needs
an extra gradle flag:

- Almalinux8 - ```docker/almalinux8/Dockerfile```, no extra flag
- ubuntu22.04 - ```docker/ubuntu22.04/Dockerfile```, needs ```-DtargetSystem=ubuntu```

```
docker build --platform linux/amd64 -t otel-webserver-module-ubuntu -f docker/ubuntu22.04/Dockerfile .
docker run --rm --platform linux/amd64 -w /otel-webserver-module otel-webserver-module-ubuntu ./gradlew runUnitTest -DtargetSystem=ubuntu
```

### Maintainers
* [Aryan Ishan](https://github.com/aryanishan1001), Cisco
* [Debajit Das](https://github.com/DebajitDas), Cisco

### Blogs
* [Instrument Apache HttpServer with OpenTelemetry](https://opentelemetry.io/blog/2022/instrument-apache-httpd-server/)

