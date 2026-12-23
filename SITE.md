# Publishing the static registry

Use [the bundle workflow](README.md) for a deployable release with its query service, MCP service, retained releases and file inventory. For template development, the following command builds a static document root on its own.

## Edit website wording

Edit [content.md](content.md) and rebuild. Each `#` heading groups entries for the editor. A `##` heading is the stable identifier that a template requests. Change the text beneath it. For example, edit `home.frameworks.link` to change the home page link, or `frameworks.introduction` to change the sentence that includes `{{ edition_count }}`.

Keep placeholder names unchanged. The build supplies their values for the page being rendered. For a link like `[Browse the hierarchy]({{ browse }})`, edit the words in brackets. The template sets the destination for the current or pinned view. The file accepts named placeholders only.

Use plain text for headings, labels and browser messages. Body paragraphs support Markdown emphasis, inline code and links. The contribution steps are a Markdown list. Templates use `text` for plain text, `inline` for a single Markdown paragraph and `block` for a Markdown block. The build inserts browser messages into the static script. No browser or query service needs the source file.

Use `topic.r1110` for a home page link to R-1110. Topics appear in file order. Add a pattern question under a key such as `question.r1110.direct_and_indirect`. Write the question on one line, leave a blank line and give a one-paragraph answer in plain text. The last part of the key supplies the link fragment, here `#direct-and-indirect`. Cite records in the answer by ID. The builder links them to the matching current or pinned view and includes the answers in Markdown. A small test catalog can omit patterns and answers whose references are unavailable. The full site tests check that every entry appears.

The Releases page and its JSON counterpart show the first official release as pending until that version is built. `release.first` must match the first official version `202701.1`. Use `beta.*` for public beta labels and `preview.*` for local previews. Cite a beta record with its full data version and the matching signed GitHub prerelease. Site links and lookup pins for a beta expire when the data version changes. Official releases retain earlier official citations unless withdrawn.

## Framework and rule labels

Framework pages sort node identifiers by their numeric components. Within a node, parts follow the order of the release’s `claims` array. Mapping references and evidence links use the same part numbers. The coverage table shows categories present across the selected editions. Each edition shows its own categories. For editions that repeat an identifier in a title, `NODE_TITLES` in [the catalog](rrsite/catalog.py) describes the prefix to remove when the number matches. These display choices leave the source identifiers and names in the data intact.

The release's node coverage is authoritative. A claim with `kind: covered` can have an uncovered portion. On a partial node, the page shows that part as Partial and lists examples from primary mappings that explicitly mark an uncovered remainder. A difference with one risk alone says nothing about coverage by other risks. Evidence pages follow the claim's full list of parent requirements, including those that have no corresponding risk link. Only the cited requirements contribute to that part.

Rule links use the actual headings and anchors from the release's classification scheme. Maintain the short explanation for each numbered rule in `rule.summary_N` in [content.md](content.md). The boundary comparison includes every pattern with at least two risks. The counts come from the selected hierarchy.

## Framework comparisons

Add one Markdown file per pair in [comparisons/](comparisons/). Use [OWASP and MITRE ATLAS](comparisons/owasp_llm_2026--mitre.md) as a starting point. In `<left>--<right>.md`, both names are edition IDs. The left edition supplies the rows in the overview. The article appears at `/compare/<left>/<right>/` when both editions are in the selected release. The index and the links from both framework pages are automatic.

Use `title` and `intro` for the heading and short answer, `left` and `right` for short labels, `scope` to describe the units being compared and `use` for practical guidance. Shared labels and the explanation of the counts live in `compare.*` in [content.md](content.md).

For each worked example, put its question on the first line of `example.<name>`, then a blank line and the explanation in Markdown. Give a concrete case and explain the limits of the comparison. In `decisions.<name>` list one row per risk, with the left entry, registry ID and right entry separated by spaces. For example, `LLM05 R-1420.005 AML.T0070` cites both decisions. A dash in either entry position means the example cites only the other decision. It makes no claim about the remaining framework.

To feature a worked example on the comparisons page, add `highlight.<name>` to the same article. Write one plain sentence explaining the distinction it illustrates. The generator supplies the question and links to the example. Every article and its full list of questions still appear under Published comparisons.

The homepage and FAQ link to the comparisons page when at least one article is available. Edit the shared goal statement under `common.goal` in [content.md](content.md) to update the homepage, About page, comparisons page and reading guides together.

The generator counts distinct risk IDs with primary direct mappings. It resolves every cited entry against the same release and displays the relationship from the risk to the entry. Check each example against the situations in both decisions when the source changes. Two entries can share a risk without describing the same event.

## Corpus studies

Add one folder per study under `studies/<slug>/` containing `study.md`, `adjudications.csv`, `subdomains.csv` and `sources.csv`. Use one relationship and pair count per line in `correspondence_rows`, separated by a vertical bar. The optional `citations` section pairs each author-year label with a URL using the same separator. Labels match the semicolon-separated `primary_sources` in the decisions CSV. The loader checks table columns, non-negative counts and expected row totals before checking the selected release, then publishes `/studies/` and `/studies/<slug>/` alongside a generated PDF and UTF-8 CSV downloads under `/data/<release>/studies/<slug>/` whenever all `required_records` exist in the release. Every cited `R-` identifier must resolve in that release. Keep study tables outside the core `Dataset` distribution metadata when their licensing differs from the registry release.

## About, governance and contributions

Edit the `about.*`, `governance.*` and `help.*` entries in [content.md](content.md). The five board profile placeholders sit under a single-hash editor heading and stay out of the published pages. As members are seated, put their details in `about.board`. Keep the charter marked as a draft until the board adopts it. Keep both contact addresses in the plain-text `(at)` format.

Help links to the public registry's `correction.yml`, `proposal.yml` and `crosswalk.yml` forms. Keep their names and `release` field IDs in sync with `issue_url` in the generator. The [correction form](https://github.com/riskregistry-ai/registry/issues/new?template=correction.yml) also accepts `record` to prefill a page, framework node or mapping. The contributor confirms the CC0 dedication on GitHub before submitting. The site stores no reports.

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

The site build sets the cache key for the icon, stylesheet, scripts and browser search index. For example, site build `202701.1.3-beta.02` loads `/releases/202701.1-beta.02/assets/registry.js?v=202701.1.3-beta.02`. Keep the query string in the cache key when serving these files. A standalone preview uses a digest of the generated assets and index. Record links, citations and API requests continue to use the data version.

## Serve the output

Serve only the document root. For a path such as `/R-1110.001`, serve the corresponding `.html` file. For a directory such as `/frameworks/`, serve `index.html`. Preserve extension-bearing files such as JSON and Markdown. Return `404.html` with HTTP 404 for missing pages.

The root shows the active release. A risk record has an HTML page, a JSON record and a Markdown definition. Its citation points into `/releases/<release>/`, where navigation, styles, search and framework links stay with the selected version. The release ZIP, manifest, schemas, core, guidance, crosswalks and generated PDF and Markdown downloads live under `/data/<release>/`.

The hierarchy, references, downloads and editorial pages remain readable without JavaScript. The optional browser script provides search over the release's static index, hierarchy and coverage filtering, citation copying and theme selection. Search accepts an ID, a `riskregistry:` reference or a pinned reference such as `riskregistry:R-1110.001@202701.1-beta.02`. The browser stores only the theme locally.

The release page uses the signed manifest's notes by default. To clarify the public wording for one version, add a plain text entry in `content.md` such as `release.notes_v202701_1_beta_02`. Replace dots and hyphens in the version with underscores. The original manifest and downloads stay unchanged.

## Search

The generator writes one `search-index.json` per release and copies the active release's index to the site root. The browser fetches it on the first query. HTTP and MCP load each release's pinned index at startup. Neither needs a separate search server.

[The index builder](rrsite/search.py) computes BM25F scores for each word in each risk. It normalizes lengths within each field and gives the name the most weight, followed by the description, the two defining fields, then the concern and search hints. The two defining fields for harms are the regime and protected subject. Keeping each word's contribution as an integer lets both clients sum the same scores. Ties use the risk ID.

Identifiers and exact titles take priority. A complete pattern name retrieves its children. Extra words must match the risk's title to receive this priority, so “direct prompt injection” finds Direct Instruction Manipulation under Prompt Injection. A partial pattern name confers no such priority. Ordinary keyword matches require all words. An unfinished phrase can still match the start of a word in a risk title.

Related risks can match words from different fields or examples. For instance, “court case” can find Hallucination and Misinformation even when the words occur in separate examples. Short searches need two distinct words in common. Searches with more than four meaningful words need three. At least one must occur in at most a quarter of the risks.

For queries without a strong match, the browser asks the registry API for additional suggestions after a pause in typing. The local matches stay available if the request fails. The [bundle builder](rrsite/embeddings.py) embeds each risk name with its hints and each of its hints separately. The [lookup service](rrquery/semantic.py) uses the same MiniLM encoder for the query and averages two cosine similarities, one for the risk as a whole and one for its closest example. A score must reach 0.35 and fall within 0.10 of the best score. These thresholds are search heuristics.

The service alternates lexical and vector suggestions, starting with lexical matches for short queries and vector matches for longer ones. It keeps up to five distinct suggestions after filtering. The site groups them under “Related risks”. HTTP and MCP mark them with `similar: true`. A release without vectors uses lexical search alone.

### Edit search terms

Edit one file per pattern in `search/<domain>/<pattern>.json` and rebuild the site. Use the pattern ID and each risk ID as keys. [R-1110](search/R-1100/R-1110.json) shows all three fields.

For a risk awaiting its first data release, set `"when_present": true` alongside its search terms. The index omits that entry until the risk appears in the selected release. Remove the flag once the risk ships.

Use `aliases` only for an alternative name a professional would recognize as referring to substantially the same risk or pattern. Write the term as it should appear after “Also known as”, preserving proper names and acronyms. The first alias appears in the page title. All aliases appear on the record, in Markdown and in the term's `alternateName` metadata. An exact alias has the same search priority as a record name. The registry's published name, definition and identifier stay unchanged.

Keep broader categories, narrower techniques, examples and possible consequences in `synonyms` or `phrases`. For example, “direct prompt injection” names R-1110.001, while “model theft” can refer to copying stored weights or extracting behavior through queries. Use `phrases` for short examples of what someone might type. Put each term in just one field per record. All three fields contribute to search.

The same wording can help people find several risks. These examples make no claim that an incident occurred or that a framework maps to a particular risk. Prefer framework titles over codes that change meaning between editions. The [compiler](rrsite/vocabulary.py) checks the IDs against the release and puts words and their associations in the public index. The source files stay in this repository. The examples appear neither on record pages nor in the registry distribution.

Search compares the words in each expression separately, ignoring word order and common filler words. A full match on a risk ranks ahead of a full match on its pattern. A full pattern match brings in all its risks. When there is no precise match, similar expressions can suggest individual risks after ordinary keyword results. Only the best expression for each record counts.

### Check search results

The browser also lists hierarchy entries and shows framework results in a separate section. Mapping a framework node to a risk does not add the publisher's words to that risk. The HTTP and MCP search operations return only risks. Class, framework and status filters narrow the same ranked results before pagination.

Keep [browser ranking](rrsite/assets/search.js) and [service ranking](rrquery/search.py) in sync. [Search tests](tests/test_search.py) compare both with Node when available. Set `RR_SITE_ROOT` to the assembled document root to check that every pattern and risk has hints, every pattern name retrieves its children and sample incident descriptions find the expected risks. For a small test catalog, pass its vocabulary directory to `python -m rrsite build` with `--search-dir`.

## Markdown and discovery

The generator builds titles, descriptions, Open Graph and Twitter card metadata and Schema.org JSON-LD from the same public records and summaries used on the page. Edit `meta.*` in [content.md](content.md) for the page descriptions and title formats. An optional `short.<edition_id>` entry gives a long framework name a shorter label. The full edition name stays in the crosswalk. The square sharing image is a 512-pixel PNG rendering of `assets/mark.svg`.

Risk pages lead with the published definition. The classification records identify their term set and hierarchy. The Data page describes the dataset and lists downloads for that version. The current and pinned views use their own canonical URLs. Search hints stay out of the definitions and metadata.

Framework summaries use each node's published coverage decision. Counts of related risks describe the links, which can include contextual evidence, companion risks and secondary attacks. The mapping page names both sides of the comparison and gives its direction. To change the wording, edit `edition.*`, `node.*` and `link.*` in [content.md](content.md).

The Data page links to `risks.csv`, `relationships.csv` and each edition’s `crosswalks/<edition>/mappings.csv` under `/data/<release>/`. The site generates these spreadsheet views separately from the signed data ZIP. They use UTF-8 with a byte order mark. Each row identifies the data version and links to current records. A relationship appears once, from source to target. A mapping runs from the registry risk to the framework node. Nodes without a mapping are available in the edition JSON.

The build writes `/sitemap.xml` from the current HTML pages’ canonical URLs. It includes the release listing and omits the error page and versioned copies. The website’s `/robots.txt` points to that sitemap and asks crawlers to skip the account and authentication paths and the `/mcp` stream. The API host serves its own `/robots.txt` at the web server and excludes only `/mcp`. Both hosts allow all crawler types.

Each HTML page links to a Markdown alternative generated from the same page body. Serve these files as `text/markdown`. The home page is `/index.md`, the framework list is `/frameworks.md`, and a node such as `/frameworks/asd_aa/future-risks.2/` has a sibling at `/frameworks/asd_aa/future-risks.2.md`. The same paths work under `/releases/<release>/`. Links to a specific section use its HTML anchor. Publisher quotations use fenced blocks to preserve the text.

`/llms.txt` indexes the reading paths, data and services. `/llms-full.txt` combines the classification guidance, rules, design decisions, framework comparisons and complete registry for the active release. It links to the individual crosswalk decisions so readers can follow the evidence for each risk. Pages identify the release by version. The manifest retains its exact date.

## Verify the generated site

Run the small public sample through the actual generator and inspect its output. The suite checks a one-file copy edit in both views and covers both forms of risk identity, links in both directions, source overlap and exclusions, a core-only release, preview and official release listings, malformed input and invalid digests.

```sh
python -m unittest discover -s tests -p 'test_site*.py' -v
```

To check every page in a complete bundle as well, supply its assembled document root. For a standalone preview without release history, supply the preview directory directly.

```sh
RR_SITE_ROOT="$OUTPUT/www" python -m unittest discover -s tests -p 'test_site*.py' -v
```

The check parses the JSON, follows local page and asset paths, verifies alternate JSON targets and fragment identifiers, and checks each index entry and mapping link. It checks current titles for duplicates and compares each page's canonical URL, title and description with its structured data and sharing tags. It runs offline.

## Where changes belong

- Published definitions, directed relationships, rule passages and framework links come from the distribution. A change to any of them needs a new data release.
- [The catalog](rrsite/catalog.py) creates the hierarchy and reverse lookup used by the generator and the query service.
- [The renderer](rrsite/build.py) produces the static records and reading formats. Edit [templates](rrsite/templates/) for presentation and navigation, and [assets](rrsite/assets/) for styling and progressive enhancement.
- [The site tests](tests/test_site.py) exercise the public command. Neither the build nor the tests require the editorial checkout.

## WebMCP

On browsers that expose `document.modelContext.registerTool`, each page offers
five read-only tools. `search_risks` uses the same hybrid search as the public
lookup service. `get_record` and `relationships` accept a registry ID.
Use `editions` to find a framework ID and `get_node` to inspect its mappings.
Calls go to the configured API origin, pin the page's data release and return
the corresponding JSON result, including its citation. Registration makes no
lookup requests. The site and separate HTTP MCP server work without WebMCP.

To check a supporting browser, open the site and run
`await document.modelContext.getTools()` in the console. Try a search and
compare the returned release and risk IDs with the same query on `/v1/search`.

## Annotated source

The builder reads ordered excerpts and Unicode character offsets directly
from the public edition. Older editions without offsets and ISO omit the panel.
Only explicit omission markers preview intervening text and link to the publisher. Expanding a marker restores the verbatim gap without assigning any mapping.

The highlight identifies the risks linked to a quoted claim. A more specific
mapping quote narrows the highlight for that risk where the quotes overlap.
The gap toggle marks explicitly uncovered spans only. The detailed part
analysis still explains any gap within a mapped claim.

## Topic guides

Each file in `topics/` defines a reading path at `/topics/<filename>`.
Use a homepage pattern from `content.md` and keep its questions there.
Write an illustrative scenario, then list the risk IDs in event order in
`chain`. Each adjacent pair must follow an existing causal relationship.
`related` adds records for comparison without asserting a causal connection.
Use `frameworks` triples of edition, node and risk ID for direct primary
mappings. Omitted editions are skipped. When a distribution lacks a participating pattern, the homepage keeps its original pattern link. The generator supplies the record
text, relationship notes, pattern backlinks and links to mapping decisions.
