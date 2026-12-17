# AI Risk Registry site copy

Edit the text under each two-hash heading. Keep the identifiers and the placeholders in double braces.
The build supplies the counts, links and examples. See [SITE.md](SITE.md) for the format.

# Home

## home.intro

A classification of risks arising from AI systems. Each risk has an identifier, a definition and an explanation of why it matters. Follow the links to see how risks relate to one another and to other frameworks.

## home.counts

{{ classes }} classes · {{ domains }} populated domains · {{ patterns }} patterns · {{ risks }} risks

## home.browse

Browse patterns and risks

## home.sample.title

Read a risk record

## home.sample.intro

Start with the defining pair, then look at the concern, related risks and framework links.

## home.sample.link

Open {{ identifier }}

## home.current

Current release

## home.releases

All releases

## home.pinned

Pinned citation

## home.frameworks.link

See how risks map to external references

## home.data.title

Data and tools

## home.data.link

Downloads, API and MCP

# Browse

## browse.intro

Open a class to explore its domains, patterns and risks. Search for a pattern by its full name to find all its risks, or describe an incident to find related risks.

## browse.class

Class

## browse.all_classes

All classes

## browse.all_frameworks

All frameworks

## browse.any_status

Any status

## browse.clear

Clear filters

## browse.expand

Expand all

## browse.collapse

Collapse all

## browse.empty

This pattern has no risks in this release.

# Search and references

## search.label

Search the registry or enter an identifier

## search.placeholder

Search, or enter an ID such as {{ example }}

## search.fallback

Follow the [classification tree]({{ browse }}) or [framework index]({{ frameworks }}) to find a record.

## reference.citation

Citation

## reference.copy

Copy citation

## reference.pinned

Pinned page

## relation.companion

Companion link

## relation.evidence

Evidence link

## relation.direction

Risk to node

# Record pages

## record.description

Description

## record.relationships

Each link illustrates a possible sequence. Follow a risk to explore its other connections.

## record.frameworks

Read each relation from this risk to the framework node. Open the relation to see where their scopes differ.

## record.domains

Domains

## record.patterns

Patterns

## record.no_children

This {{ kind }} has no child records in this release.

## record.links

Framework links held by risks

## record.links_scope

The links below apply to individual risks in this pattern.

## record.links_table

Links by framework node

## record.history

History

## record.introduced

Introduced

## record.deprecated

Deprecated

## record.superseded_by

Superseded by

## record.siblings

Within this pattern

## record.guide

How to read this record

# Definitions and relationships

## record.control

Control

## record.object

Object of control

## record.regime

Protective regime

## record.subject

Protected subject

## record.concern

Concern

## edge.causes

Can cause

## edge.caused_by

Can result from

## edge.exploits

Exploits

## edge.exploited_by

Can be exploited by

## edge.enabled_by

Can be enabled by

## edge.enables

Can enable

## relation.equivalent

covers the same situations as

## relation.subset_of

covers a subset of

## relation.superset_of

covers a superset of

## relation.related

overlaps with

# Frameworks

## frameworks.introduction

This release covers {{ edition_count }} framework editions.

## frameworks.one_edition

This release covers {{ edition_count }} framework edition.

## frameworks.crosswalks

Each crosswalk explains which situations its source describes, where they overlap registry risks and what remains uncovered.

## frameworks.edition

Framework and edition

## frameworks.nodes

Nodes

## frameworks.risks

Risks linked

## frameworks.legend

Reading the table

## frameworks.coverage

A node is one item in a particular edition, such as a threat, requirement or outcome. Coverage describes the situations linked to risks across the entire node. Several risks together can provide full coverage.

## frameworks.full_title

Full

## frameworks.full

Registry risks cover all in-scope situations.

## frameworks.partial_title

Partial

## frameworks.partial

Registry risks cover some in-scope situations and leave others uncovered. A part can have a gap even when it links to several risks.

## frameworks.none_title

None

## frameworks.none

The node is in scope, with no direct coverage.

## frameworks.out_of_scope_title

Out of scope

## frameworks.out_of_scope

The item falls outside the scope of risk mapping.

## frameworks.counts

Risk counts refer to distinct risks in an edition. The same risk can appear in several editions.

## frameworks.empty

This release contains the registry core alone. [Browse the hierarchy]({{ browse }})

# Framework editions

## edition.summary

{{ nodes }} nodes · {{ risks }} linked risks

## edition.nodes

Framework nodes

## edition.find

Find a node

## edition.placeholder

Search by name or ID

## edition.any_coverage

Any coverage

## edition.table

Nodes and coverage

## edition.title

Edition

## edition.crosswalk

Crosswalk

## edition.revision

Revision

## edition.source_type

Source type

## edition.pinned

Pinned edition

## edition.json

Full JSON

# Framework nodes

## node.link_count

{{ count }} links

## node.one_link

1 link

## node.part

Part {{ number }}

## node.contents

What the node contains

## node.parts

Partial means some in-scope situations have a matching risk and others do not. Uncovered means none do. Excluded parts fall outside the registry’s scope and do not count against coverage.

## node.evidence

Requirements this evidence supports

## node.gaps

Examples with a coverage gap

## node.gap_note

Each example includes a situation the linked risks leave uncovered. Follow the risk link to see which parts overlap.

## node.object

Object

## node.condition

Condition

## node.failure

Failure

## node.no_parts

This edition does not break the node into parts.

## node.links

Links to registry risks

## node.direction

Follow a link to see its reasoning. The relation runs from each risk to this node.

## node.links_table

Links to risks

## node.relation

Relation to node

## node.no_links

No links in this edition.

## node.alternatives

Alternatives considered ({{ count }})

## node.publisher

Publisher’s record ↗

## node.method

How we mapped this edition

# Framework links

## link.record

Link record

## link.risk

Registry risk

## link.control

The risk {{ relation }} the situations the control seeks to prevent.

## link.direct

The risk {{ relation }} the situations described by this node.

## link.context

This {{ basis }} link supplies context. It contributes no direct coverage.

## link.secondary

This secondary link identifies an attack the control helps prevent. The primary links describe failures in the control itself.

## link.reasoning

Reasoning

## link.evidence

Evidence for

## link.parts

Parts of {{ node }}

## link.overlap

Where the scopes overlap

## link.shared

Shared

## link.registry_only

Registry only

## link.upstream_only

Source only

## link.covered_by

Covered by

## link.remainder

Part remains uncovered

## link.generic_uninstantiated

No specific instance identified

## link.no_cases

No separate cases.

## link.guide

Reading this link

## link.definitions

Relation definitions

# Methodology and identifier scheme

## spec.expansion

Identifiers currently use decimal digits. If more space is needed, the registry can use hexadecimal digits (0–9 and A–F) without making identifiers longer.

## boundaries.introduction

When two entries seem to fit, first identify the subject. For a threat, failure mode or governance failure, compare the control and its object. For harms, compare the interests protected.

## boundaries.examples

Worked examples

## boundaries.compare_title

Compare risks within a pattern

## boundaries.compare

Of the {{ total }} patterns, {{ count }} contain at least two risks. Open one below to compare the risks and their defining pairs. [Browse all patterns]({{ browse }}) to see single-risk patterns too.

## method.rules_title

Classification rules at a glance

## rule.summary_1

Identify the event, condition, omission or harm that a requirement addresses.

## rule.summary_2

Decide whether the statement describes an adversary's conduct, a technical condition, an organizational failure or a harm.

## rule.summary_3

Check whether the risk is specific to AI or AI contributes substantially to it. For a harm, identify the source that recognizes the injury as an AI harm.

## rule.summary_4

Choose the domain where the mechanism is best controlled or the type of injury belongs.

## rule.summary_5

Identify the facts that would establish or rule out the risk and where a reviewer can observe them.

## rule.summary_6

Locate the earliest point in the causal chain where all the defining facts hold.

## rule.summary_7

Match the technique, failure mechanism, broken process or kind of harm to a pattern within the domain.

## rule.summary_8

Distinguish independent protection decisions from incomplete coverage of one requirement. For harms, compare the protected interests.

## rule.summary_9

Assign a new identifier within the chosen pattern only after establishing a distinct risk.

## rule.summary_10

From version 1.0, a published identifier stays fixed even when its name or description changes.

## method.links_title

How to read a framework link

## method.links

Read from the registry risk to the framework node. For a control, the comparison concerns the situations the control is intended to prevent.

## method.equivalent_title

Equivalent

## method.equivalent

Both describe the same situations.

## method.subset_title

Subset

## method.subset

Every situation in the risk fits the node. The node also covers other situations.

## method.superset_title

Superset

## method.superset

Every situation in the node fits the risk. The risk also covers other situations.

## method.related_title

Related

## method.related

They share some situations. Each also covers situations outside the other.

## method.secondary

A secondary link identifies an attack the control helps prevent. This distinction is separate from the basis for the link. A direct mapping and an evidence link can each be secondary.

## method.context

Companion and evidence links provide context for a direct mapping. Their presence alone does not establish coverage.

## method.full_spec

Full identifier scheme

## method.rules_markdown

Rules in Markdown

# Releases

## release.first

202701.1

## release.pending

(pending)

## release.first_note

This will be the first official release of the AI Risk Registry.

## release.notes_v202701_1_beta_02

This beta revises crosswalk coverage and adds five causal links involving memorization, evaluation and safeguard fragility.

## beta.version

Beta {{ version }}

## beta.label

Beta

## beta.current

Current beta

## beta.notes

Beta notes

## beta.viewing

Viewing beta

## beta.archive

Signed beta on GitHub

## beta.crosswalk_citation

AI Risk Registry {{ version }}, {{ record }}

## beta.cite

Cite the record ID with the [signed beta on GitHub]({{ archive }}). This site's beta links expire when the data version changes.

## preview.version

Preview {{ version }}

## preview.label

Preview

## preview.current

Current preview

## preview.notes

Preview notes

## preview.viewing

Viewing preview

## release.summary

In this release

## release.structure

[{{ risk_total }}]({{ browse }}) in {{ class_count }} classes, {{ domain_count }} populated domains and {{ pattern_count }} patterns

## release.relationships

{{ count }} directed relationships

## release.editions

{{ count }} crosswalk editions

## release.browse

Browse the release

## release.data

Release data

## release.cite_title

How to cite this release

## release.cite

Include the release after the identifier. A pinned reference keeps the definition and its published mappings together.

## release.deprecated

Deprecated records

## release.introduction

Each release identifies a core dataset and the crosswalk editions published with it. Open a release to browse its definitions.

## release.current

Current

# Data and API

## data.introduction

Download release {{ release_link }} or look up a record. The public interfaces accept anonymous, read-only requests.

## data.download

Download release .zip

## data.print

Print edition .pdf

## data.markdown

Registry .md

## data.files

The [core JSON]({{ core }}) contains the classification, risks and directed relationships. Each [crosswalk edition]({{ frameworks }}) has its own JSON file.

## data.verify

Check the [manifest]({{ manifest }}) against a trusted release reference, then compare each file with its SHA-256 digest. The print and Markdown editions are generated from the same release.

## data.file_list

Files in the release manifest

## data.query_api

Query API

## data.parameters

Send requests to `{{ api }}`. Use the [OpenAPI description]({{ openapi }}) for parameters and response shapes. Supply `release={{ version }}` for an exact lookup.

## data.requests

Example API requests

## data.request

Request

## data.example

Example

## data.children

Children

## data.rules

Rules

## data.crosswalks

Crosswalks

## data.mcp_title

Model Context Protocol

## data.endpoint

Use this Streamable HTTP endpoint with an MCP client.

## data.operations

Resolve an identifier with `get_record`, navigate with `browse` and `search`, or follow `relationships`. Use `rules`, `editions`, `get_node` and `releases` for source context.

## data.mcp

MCP

## data.formats

Record formats

## data.schemas

Schemas

# Using the registry

## use.introduction

Use a registry identifier to give readers the same starting point across documents, reports and systems.

## use.find_title

Find a risk

## use.find

[Browse the hierarchy]({{ browse }}) or search for a phrase. Read the description and concern alongside the defining pair. For a harm, look for the protected subject. For other risks, look for the control and the object it acts on.

## use.classify_title

Classify a statement

## use.classify

Identify what the statement is about. An adversary can exploit a technical condition, an organization can fail in a duty, and a person can suffer harm. One incident can involve all four.

## use.compare

Use the [classification rules]({{ spec }}) to locate each part and the [boundary guide]({{ boundaries }}) to distinguish nearby risks.

## use.framework_title

Start from another framework

## use.framework

Choose a [framework edition]({{ frameworks }}). Open a node to see coverage across its parts. Follow a link to compare the situations both sources share and those unique to each.

## use.cite

For an exact reference, include the release. The pinned page preserves the definition and crosswalks you used.

## use.tools_title

Use the data in your own tools

## use.tools

[Download a release]({{ data }}) for local use. The API accepts queries for individual records and relationships. MCP provides a read-only interface to the same material.

## use.reference

Quick reference

## use.example

Example record

## use.more

More information

# Frequently asked questions

## faq.coverage_question

What does the registry cover?

## faq.coverage

It describes risks that arise from AI systems. The hierarchy distinguishes adversarial conduct, technical conditions, organizational failures and harm. A record identifies the risk and explains why it matters.

## faq.frameworks_question

How does it relate to other frameworks?

## faq.frameworks

Each [crosswalk]({{ frameworks }}) describes a particular edition. Use the source link to check the publisher’s wording and the relation to understand the overlap.

## faq.compliance_question

Does a mapping establish compliance?

## faq.compliance

No. Coverage describes how closely two definitions correspond. Whether a particular duty applies or has been met depends on facts about the organization and its activities.

## faq.partial_question

Why might a node have partial coverage?

## faq.partial

A publisher may combine several situations in one node. An individual risk can capture one of them precisely while others extend beyond the registry. The node page records those limits.

## faq.changes_question

Can a risk change?

## faq.changes

Corrections receive a new release. Include a release in your citation when it matters which definition you read. The [identifier scheme]({{ spec }}) explains the stability rules.

## faq.correction_question

How do I propose a correction?

## faq.correction

Open the [correction form on GitHub]({{ correction }}). Identify the record and release, describe a concrete case or factual error, and suggest a change.

# Licensing and contributions

## licensing.intro

The AI Risk Registry is free to use in almost all circumstances, including within commercial organizations.

## licensing.scope

You need a separate license only when you incorporate the registry into a commercial product or service that enables others to assess or monitor risks. Developing and distributing open-source software is expressly permitted.

## licensing.uses_link

When you need a license

## licensing.uses_title

Do I need a commercial license?

## licensing.uses

| What you want to do | Commercial license required |
| --- | --- |
| Assess or govern your organization's own AI systems | No |
| Embed the registry in internal applications, policies or risk registers | No |
| Teach a course, conduct training or publish educational materials, including for a fee | No |
| Conduct research or publish articles, books or other commentary | No |
| Provide individualized legal, consulting, audit or risk assessment services, including with the assistance of software | No |
| Include registry content in client opinions, assessments and reports | No |
| Cite risk identifiers, names or the classification hierarchy in a commercial product | No |
| Develop or distribute open-source software incorporating the registry | No |
| Deploy that software for internal use | No |
| Operate a noncommercial risk evaluation service for others | No |
| Incorporate the registry into a proprietary risk evaluation product offered commercially to others | **Yes** |
| Operate a commercial risk evaluation service for others, including one using open-source software | **Yes** |

## licensing.attribution_note

Attribution requirements apply when sharing registry content. A service can be commercial even if users are not charged directly.

## licensing.license_title

The license

## licensing.license

The AI Risk Registry is published under the [Creative Commons Attribution-NonCommercial 4.0 International License]({{ cc }}) (CC BY-NC 4.0), together with the additional permissions below.

## licensing.extension

These permissions extend the uses allowed under the Creative Commons license, including many commercial uses.

## licensing.cc_text

Creative Commons license text

## licensing.permissions

Additional permissions

## licensing.permissions_download

Additional permissions (.md)

## licensing.license_download

CC BY-NC 4.0 (.txt)

## licensing.credit_title

How to give credit

## licensing.credit

When sharing registry content, credit the AI Risk Registry Contributors. Identify the release and the applicable license, and indicate any changes you made.

## licensing.attribution

AI Risk Registry Contributors. [AI Risk Registry]({{ registry }}), release {{ version }}. Licensed under [CC BY-NC 4.0]({{ cc }}) with [additional permissions]({{ permissions }}).

## licensing.citation

When referring to an individual risk, include its identifier.

## licensing.example

AI Risk Registry, release {{ version }}, {{ identifier }}.

## licensing.third_party_title

Third-party materials

## licensing.third_party

The registry includes references and mappings to standards, legislation, risk taxonomies and other external publications.

The registry's license covers its original classifications, definitions, explanations, relationships and mapping analysis. Rights in third-party materials remain with their respective owners.

## licensing.commercial_title

Commercial licensing

## licensing.commercial

If you are developing a commercial risk evaluation product or service that incorporates the registry, contact us to obtain a commercial license.

Commercial licensing terms apply equally to all vendors, including organizations that support or contribute to the registry.

## licensing.contact

licensing@riskregistry.ai

## licensing.release_title

Using a release

## licensing.release

This distribution is available for local evaluation. Publication and redistribution terms are pending. Refer to the source terms for each framework before reusing publisher material.

## licensing.frameworks

Each [crosswalk]({{ frameworks }}) identifies its source and applicable terms.

## licensing.responsibility_title

Editorial responsibility

## licensing.responsibility

Risk Registry maintains the definitions and mappings. Reviewers reach independent judgments before reconciling them against the evidence. Maintainers publish approved changes in versioned releases.

## licensing.host

Model Monster supports the registry by providing hosting.

## licensing.proposal

We review corrections in GitHub Issues. Reports are public, so leave out confidential information.

## licensing.steps

1. Name the record and release. For a mapping, include the edition and source node.
2. Quote the statement in question and give a concrete counterexample or identify a factual error.
3. Suggest wording and cite the source or nearby record that supports it.

## licensing.contribution

The form asks you to dedicate your original contributions to the public domain under [CC0 1.0 Universal]({{ cc0 }}).

## licensing.open_issue

Open correction form on GitHub

# Missing pages

## missing.explanation

The requested page or release could not be found. Check the identifier, or open the [release history]({{ history }}) to locate an earlier definition.

# Page titles

## browse.title

Browse the registry

## method.title

How the registry classifies risks

## spec.title

Identifier scheme and rules

## decisions.title

Design decisions

## boundaries.title

Boundary guide

## use.title

How to use the registry

## faq.title

Frequently asked questions

## missing.title

Record unavailable

## link.title

{{ risk }} and {{ node }}

# Site and navigation

## site.title

AI Risk Registry

## nav.browse

Browse

## nav.frameworks

Frameworks

## nav.methodology

Methodology

## nav.releases

Releases

## nav.data

Data & API

## nav.use

Using the risks

## nav.spec

Identifier scheme

## nav.classification

Classification

## nav.licensing

Licensing

## nav.faq

FAQ

## site.mark

R-

## site.wordmark

riskregistry

## nav.skip

Skip to content

## nav.home

AI Risk Registry home

## nav.main

Main

## nav.boundaries

Boundaries

## nav.decisions

Decisions

## nav.search

Search the registry

## nav.theme

Change theme

## nav.viewing

Viewing release

## nav.current

Open current registry

## nav.footer

Footer

## nav.release

Release

## nav.terms

Licensing and contributions

# Shared labels

## common.reference

Reference

## common.contents

On this page

## common.breadcrumb

Breadcrumb

## common.json

JSON

## common.downloads

Downloads

## common.correction

Propose a correction

## common.github_correction

Propose a correction on GitHub

## common.search

Search

## common.record

Record

## common.node

Node

## common.relationships

Relationships

## common.release

Release {{ version }}

## common.release_notes

Release notes

## common.cite

Cite a risk

## common.framework_coverage

Framework coverage

## common.risk_count

{{ count }} risks

## common.framework

Framework

## common.status

Status

## common.risks

Risks

## common.risk

Risk

## common.markdown

Markdown

## common.coverage

Coverage

## common.source

Source

## common.publisher_wording

Publisher’s wording

## common.framework_node

Framework node

## common.mapping_method

Mapping method

## common.framework_links

Framework links

## common.links

Links

## common.core

Core

## common.id

ID

## common.classification_rules

Classification rules

# Browser messages

## js.theme

Theme: {{ mode }}. Switch to {{ next }}.

## js.theme.system

system

## js.theme.light

light

## js.theme.dark

dark

## js.copied

Copied

## js.copy_failed

Select citation to copy

## js.nodes

{{ count }} of {{ total }} nodes

## js.searching

Searching…

## js.result

{{ count }} result

## js.results

{{ count }} results

## js.no_results

No matching records. Try another phrase or clear the filters.

## js.registry_results

Registry ({{ count }})

## js.related

Related risks ({{ count }})

## js.framework_results

Frameworks and nodes ({{ count }})

## js.pattern

Pattern

## js.more_registry

Show more registry results

## js.more_frameworks

Show more framework results

## js.search_error

The search index is unavailable. Browse the hierarchy below.

## js.unavailable

Search unavailable

## js.risk

{{ count }} risk

## js.risks

{{ count }} risks

# Downloads

## print.intro

Definitions and concerns for {{ count }} risks. For relationships, sources and crosswalks, visit {{ url }}.

## download.secondary

secondary

# Discovery

## discovery.read

Read the control, its object and the concern. For a harm, identify the protected subject. The listed laws are examples. Follow the relationships to see what can enable a risk and what it can cause.

## discovery.cite

Cite the identifier with the exact data version.

## discovery.crosswalks

Read each comparison from the registry risk to the source. Follow the link for the reasoning and limits of the match. Coverage alone cannot establish compliance.

## discovery.full

Classification guidance and complete registry

## discovery.registry

Complete registry in Markdown

## discovery.data

Public data and usage

## discovery.manifest

Manifest

## discovery.openapi

OpenAPI

## discovery.query

Use `release={{ version }}` to query this version.
