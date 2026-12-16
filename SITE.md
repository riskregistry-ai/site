# Publishing the static registry

Use [the bundle workflow](README.md) for a deployable release with its query service, MCP service, retained releases and file inventory. For template development, the following command builds a static document root on its own.

## Edit website wording

Edit [content.md](content.md) and rebuild. Each `#` heading groups entries for the editor. A `##` heading is the stable identifier that a template requests. Change the text beneath it. For example, edit `home.frameworks.link` to change the home page link, or `frameworks.introduction` to change the sentence that includes `{{ edition_count }}`.

Keep placeholder names unchanged. The build supplies their values for the page being rendered. For a link like `[Browse the hierarchy]({{ browse }})`, edit the words in brackets. The template sets the destination for the current or pinned view. The file accepts named placeholders only.

Use plain text for headings, labels and browser messages. Body paragraphs support Markdown emphasis, inline code and links. The contribution steps are a Markdown list. Templates use `text` for plain text, `inline` for a single Markdown paragraph and `block` for a Markdown block. The build inserts browser messages into the static script. No browser or query service needs the source file.

The Releases page and its JSON counterpart show the first official release as pending until that version is built. `release.first` must match the first official version `202701.1`. Use `beta.*` for public beta labels and `preview.*` for local previews. Cite a beta record with its full data version and the matching signed GitHub prerelease. Site links and lookup pins for a beta expire when the data version changes. Official releases retain earlier official citations unless withdrawn.

## Framework and rule labels

Framework pages order node and part identifiers by their numeric components. Each node numbers its parts in that order. Mapping references use the same numbers and link to the corresponding parts. The coverage table shows categories present across the selected editions. Each edition shows its own categories. For editions that repeat an identifier in a title, `NODE_TITLES` in [the catalog](rrsite/catalog.py) describes the prefix to remove when the number matches. These display choices leave the source identifiers and names in the data intact.

The release's node coverage is authoritative. A claim with `kind: covered` can have an uncovered portion. On a partial node, the page shows that part as Partial and lists examples from primary mappings that explicitly mark an uncovered remainder. A difference with one risk alone says nothing about coverage by other risks. Evidence pages follow the claim's full list of parent requirements, including those that have no corresponding risk link. Only the cited requirements contribute to that part.

Rule links use the actual headings and anchors from the release's classification scheme. Maintain the short explanation for each numbered rule in `rule.summary_N` in [content.md](content.md). The boundary comparison includes every pattern with at least two risks. The counts come from the selected hierarchy.

## Corrections

Correction links open [the registry issue form](https://github.com/riskregistry-ai/registry/issues/new?template=correction.yml) with the selected release and, where available, the record, framework node or mapping. Keep the `release` and `record` field IDs in the registry repository's `.github/ISSUE_TEMPLATE/correction.yml` in sync with `correction_url` in the generator. The contributor confirms the CC0 dedication on GitHub before submitting. The site stores no reports.

## Licensing page

Edit the guidance and commercial contact in [content.md](content.md). The terms displayed under
“Additional permissions” come directly from the release's verified `ADDITIONAL-PERMISSIONS.md`.
The data distribution and ZIP include this document and the complete `LICENSE.txt`.
Edit the legal terms in the authoring repository and select the new distribution when rebuilding.
Older releases keep their original terms.

## Build a preview

Use the repository's locked Python environment. WeasyPrint needs Pango and its native dependencies. On Apple Silicon with Homebrew, set `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` if the dynamic loader cannot find them.

Set `RELEASE_DIR` to the verified public distribution directory and `MANIFEST_SHA256` to the independently retained digest of its manifest. Use the standalone verifier in the public data release before building. Set `OUTPUT` to a new or empty directory. The generator creates its parent directory when necessary.

```sh
uv sync --frozen --extra test
source .venv/bin/activate
python -m rrsite build \
  --release "$RELEASE_DIR" \
  --manifest-sha256 "$MANIFEST_SHA256" \
  --output "$OUTPUT" \
  --origin https://local.riskregistry.ai \
  --api-origin https://local.api.riskregistry.ai
```

Choose the two origins at build time. Links to publishers are ordinary references. The site loads no remote font, script, image or stylesheet. The design uses IBM Plex Sans and IBM Plex Mono where installed, with system fonts elsewhere.

The generator stages the files listed in the manifest, verifies the requested digest and each file hash, and reads the staged records to build the site. It refuses a nonempty output directory. Failed validation or rendering leaves the chosen destination unchanged. A successful build prints the release identifier. Keep the destination separate from the data checkout.

`--history` reads release dates and identifiers from an earlier verified document root. The [bundle builder](bundle.py) uses this option to retain those earlier records, files and assets alongside the new release. Use that builder whenever prior versions must be reachable.

## Serve the output

Serve only the document root. For a path such as `/R-1110.001`, serve the corresponding `.html` file. For a directory such as `/frameworks/`, serve `index.html`. Preserve extension-bearing files such as JSON and Markdown. Return `404.html` with HTTP 404 for missing pages.

The root shows the active release. A risk record has an HTML page, a JSON record and a Markdown definition. Its citation points into `/releases/<release>/`, where navigation, styles, search and framework links stay with the selected version. The release ZIP, manifest, schemas, core, guidance, crosswalks and generated PDF and Markdown downloads live under `/data/<release>/`.

The hierarchy, references, downloads and editorial pages remain readable without JavaScript. The optional browser script provides search over the release's static index, hierarchy and coverage filtering, citation copying and theme selection. Search accepts an ID, a `riskregistry:` reference or a pinned reference such as `riskregistry:R-1110.001@202612.0`. The browser stores only the theme locally.

## Markdown and discovery

Each HTML page links to a Markdown alternative generated from the same page body. Serve these files as `text/markdown`. The home page is `/index.md`, the framework list is `/frameworks.md`, and a node such as `/frameworks/asd_aa/future-risks.2/` has a sibling at `/frameworks/asd_aa/future-risks.2.md`. The same paths work under `/releases/<release>/`. Links to a specific section use its HTML anchor. Publisher quotations use fenced blocks to preserve the text.

`/llms.txt` indexes the reading paths, data and services. `/llms-full.txt` combines the classification guidance, rules, design decisions and complete registry for the active release. It links to the individual crosswalk decisions so readers can follow the evidence for each risk. Pages identify the release by version. The manifest retains its exact date.

## Verify the generated site

Run the small public sample through the actual generator and inspect its output. The suite checks a one-file copy edit in both views and covers both forms of risk identity, links in both directions, source overlap and exclusions, a core-only release, preview and official release listings, malformed input and invalid digests.

```sh
python -m unittest discover -s tests -p 'test_site*.py' -v
```

To check every page in a complete bundle as well, supply its assembled document root. For a standalone preview without release history, supply the preview directory directly.

```sh
RR_SITE_ROOT="$OUTPUT/www" python -m unittest discover -s tests -p 'test_site*.py' -v
```

The check parses the JSON, follows local page and asset paths, verifies alternate JSON targets and fragment identifiers, and checks each index entry and mapping link. It runs offline.

## Where changes belong

- Published definitions, directed relationships, rule passages and framework links come from the distribution. A change to any of them needs a new data release.
- [The catalog](rrsite/catalog.py) creates the hierarchy and reverse lookup used by the generator and the query service.
- [The renderer](rrsite/build.py) produces the static records and reading formats. Edit [templates](rrsite/templates/) for presentation and navigation, and [assets](rrsite/assets/) for styling and progressive enhancement.
- [The site tests](tests/test_site.py) exercise the public command. Neither the build nor the tests require the editorial checkout.
