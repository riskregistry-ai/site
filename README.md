# AI Risk Registry website

Build the site from a selected, verified public distribution. The generator needs no editorial workspace, product checkout, database or keys. It produces a static document root and a small read-only HTTP service for combined queries and MCP.

Edit website wording in [content.md](content.md). The [editing guide](SITE.md#edit-website-wording) explains the placeholders and how the build uses them.

## Local build

Use Python 3.12 or later with uv and the native libraries for WeasyPrint. On Apple Silicon with Homebrew, set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` if required by Pango. Install the declared packages and test with

```sh
uv sync --frozen --extra test
source .venv/bin/activate
python -m unittest discover -s tests
```

Set RELEASE_DIR to a release directory from a public checkout, MANIFEST_SHA256 to its independently retained manifest digest and OUTPUT to a new directory. Verify the release with its standalone verifier first. Choose the origins used for this build.

```sh
python bundle.py --release "$RELEASE_DIR" --manifest-sha256 "$MANIFEST_SHA256" \
  --generator "$(git rev-parse HEAD)" --site-version 202612.0.1 \
  --origin https://local.riskregistry.ai --api-origin https://local.api.riskregistry.ai \
  --output "$OUTPUT"
```

For subsequent releases add `--history <previous verified bundle>/www`. The build retains pinned pages and data. The bundle manifest identifies the generator, distribution, service, indexes and all static files. Save the printed SHA-256 separately for selection by the host. A template change alone needs only a new site version.

## Serving

The host verifies the bundle, serves only `www/` as static content with directory indexes and extensionless HTML URLs, and routes the API origin's `/openapi.json`, `/v1/*` and the website's `/mcp` to the following process. The service uses the public data installed inside the bundle.

```sh
(cd "$OUTPUT/service" && python -B -m rrquery --port 8846)
```

The service listens on loopback. Public queries need no account. See `/openapi.json` for exact arguments. The same operations appear as read-only MCP tools using Streamable HTTP. A release parameter selects a known version. Unknown versions fail explicitly. Query text is limited to 200 characters, page size to 100 results, traversal to three edges of depth and requests to 240 per client per minute for this local process. With the process stopped, static browsing, JSON records, citation URLs and bulk downloads remain available.

See SITE.md for the standalone generator and layout. Do not install the private editorial sources or a tenant dataset on the public service.
