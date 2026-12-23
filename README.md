# AI Risk Registry website

Build the site from a selected, verified public distribution. The generator needs no editorial workspace, product checkout, database or keys. It produces a static document root and a small read-only HTTP service for combined queries and MCP.

Edit website wording in [content.md](content.md). The [editing guide](SITE.md#edit-website-wording) explains the placeholders and how the build uses them.

Edit [framework comparisons](SITE.md#framework-comparisons) in [comparisons/](comparisons/). Each article draws its counts and citations from two published crosswalks.

Edit [corpus studies](SITE.md#corpus-studies) in [studies/](studies/). Each study pairs editorial analysis with verified CSV tables and renders when its required risk identifiers are present in the selected release.

Edit [aliases and search terms](SITE.md#edit-search-terms) in [search/](search/). Each pattern has one file for the pattern and its risks. Only `aliases` supplies public alternative names.

## Local build

Use Python 3.12 or later with uv and the native libraries for WeasyPrint. On Apple Silicon with Homebrew, set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` if required by Pango. Install the declared packages and test with

```sh
uv sync --frozen --extra test
source .venv/bin/activate
python -m unittest discover -s tests
```

Set RELEASE_DIR to a release directory from a public checkout, MANIFEST_SHA256 to its independently retained manifest digest and OUTPUT to a new directory. Verify the release with its standalone verifier first. Set `SITE_VERSION` to the matching site version, for example `202701.1.1-beta.02` for `202701.1-beta.02`. Choose the origins used for this build.

```sh
python bundle.py --release "$RELEASE_DIR" --manifest-sha256 "$MANIFEST_SHA256" \
  --generator "$(git rev-parse HEAD)" --site-version "$SITE_VERSION" \
  --origin https://local.riskregistry.ai --api-origin https://local.api.riskregistry.ai \
  --output "$OUTPUT"
```

The first bundle build downloads the pinned [MiniLM encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and tokenizer. The builder verifies both SHA-256 hashes and caches them in `.site-cache/`. The model, its Apache 2.0 license and the [search vectors](SITE.md#search) ship in `service/semantic/`. The browser never downloads the model. A standalone `python -m rrsite build` produces the static site with lexical search only.

For an official build after `202701.1.1`, add `--history <previous verified bundle>/www` to retain older official pages and data. The release workflow filters out withdrawn entries before this step. The bundle manifest identifies the generator, distribution, service, indexes and all static files. Save the printed SHA-256 separately for selection by the host. A template change alone needs only a new site version.

## Signed GitHub releases

Before the first beta, enable immutable releases in both public repositories. Restrict creation of `v*` tags to maintainers and prevent updates or deletion. The [workflow](.github/workflows/release.yml) runs read-only checks on pull requests and pushes to main. Its publishing job runs only for tags pushed to `riskregistry-ai/site`. GitHub OIDC provides the signing identity.

Publish the [data release](https://github.com/riskregistry-ai/registry/releases) first. Choose a site tag higher than all published builds. Insert the build number before the beta suffix, starting at 1 for each new data version. Increase just the build number for a site correction. A change to the registry needs a new data version.

| Registry tag | Site tag |
| --- | --- |
| `v202701.1-beta.01` | `v202701.1.1-beta.01`, then `v202701.1.2-beta.01` for a site fix |
| `v202701.1-beta.02` | `v202701.1.1-beta.02` |
| `v202701.1` | `v202701.1.1` |

Only the first official release can have betas, numbered `01` through `99`. To rehearse the next build locally, use the locked environment above, an authenticated GitHub CLI and Cosign. Choose a new output directory. This reads published inputs and leaves an unsigned local archive.

```sh
tag=v202701.1.2-beta.02
python -m rrsite.release --tag "$tag" --generator "$(git rev-parse HEAD)" --output dist
RR_SITE_ROOT=dist/bundle/www python -m unittest discover -s tests
```

When ready to publish, tag the reviewed site commit and push that tag.

```sh
git tag "$tag" HEAD
git push origin "refs/tags/$tag"
```

CI checks the registry index on main and the exact registry archive's signature and manifest. Each beta and the first official build start with empty history. Later builds retain available releases from the highest signed official site. CI tests the assembled site, signs the archive, attaches both files to a draft, verifies them and publishes the release. Betas are GitHub prereleases. If a run fails after creating a draft, inspect the failure and remove the unpublished draft before retrying. Corrections to a published release need a new tag. Hosting is a separate step.

To verify a published build, select its tag independently and run these commands in an empty directory before extracting the archive.

```sh
tag=v202701.1.1-beta.02
archive="site-${tag#v}.tar.gz"
gh release download "$tag" --repo riskregistry-ai/site \
  --pattern "$archive" --pattern "$archive.sigstore.json"
cosign verify-blob "$archive" --bundle "$archive.sigstore.json" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  --certificate-identity "https://github.com/riskregistry-ai/site/.github/workflows/release.yml@refs/tags/$tag"
```

The archive contains `www/`, `service/` with its dependency lock and `bundle.json` with the versions, generator revision, origins and file hashes.

## Serving

The host verifies the bundle, serves only `www/` as static content with directory indexes and extensionless HTML URLs, and routes the API origin's `/openapi.json`, `/v1/*` and both origins' `/mcp` to the following process. The service uses the public data installed inside the bundle.

Include `numpy`, `onnxruntime` and `tokenizers` from the bundle's dependency lock in the lookup Python environment for hybrid search. The service encodes queries on the CPU and needs no network access to a model provider. If those packages are missing, startup logs a warning and search uses the lexical index alone.

```sh
(cd "$OUTPUT/service" && python -B -m rrquery --port 8846)
```

The service listens on loopback. Public queries need no account. See `/openapi.json` for exact arguments. The same operations appear as read-only MCP tools using Streamable HTTP. A release parameter selects a known version. Unknown versions fail explicitly. Query text is limited to 200 characters, page size to 100 results, traversal to three edges of depth and requests to 240 per client per minute for this local process. With the process stopped, static browsing, JSON records, citation URLs and bulk downloads remain available.

See SITE.md for the standalone generator and layout. Do not install the private editorial sources or a tenant dataset on the public service.

## Licensing

The [MIT License](LICENSE) covers only the project's software code and its technical documentation.

Registry content, including risk definitions, crosswalks, methodology and editorial text, is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) with [additional permissions](https://riskregistry.ai/use/licensing#additional-permissions). Third-party materials retain their own licenses.
