# AI Risk Registry site copy

Edit the text under each two-hash heading. Keep the identifiers and the placeholders in double braces.
The build supplies the counts, links and examples. See [SITE.md](SITE.md) for the format.

# Home

## home.intro

The AI Risk Registry is a vendor-neutral taxonomy that provides a common, repeatable way to identify, classify and cite AI risks.

## home.records

Different frameworks often give the same risk different names or group distinct risks under a single heading.

## home.crosswalks

The registry defines individual risks, explains how to distinguish them and shows how they correspond to established frameworks.

## common.goal

Our goal is for two professionals examining the same circumstances to identify the same risk, whatever framework, method or software they use.

## home.why

Why use a common risk registry?

## home.topics

Explore common AI risks

## topic.r1110

Prompt injection

## topic.r1120

Jailbreaks

## topic.r2120

Hallucinations

## topic.r1420

Data poisoning

## topic.r2150

Behavioral bias

## topic.r3510

Human oversight

## topic.r4510

Discrimination

## home.counts

{{ classes }} classes · {{ domains }} populated domains · {{ patterns }} patterns · {{ risks }} risks

## home.browse

Browse patterns and risks

## home.sample.title

Read a risk record

## home.sample.intro

Read the definition and the pair that distinguishes this risk. Then explore why it matters and how it relates to other risks and frameworks.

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

## search.placeholder

Search by risk, identifier or incident description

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

## record.aliases

Also known as *{{ names }}*.

## record.questions

Common questions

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

# Pattern questions

## question.r1110.direct_and_indirect

What is the difference between direct and indirect prompt injection?

In direct prompt injection (R-1110.001), the adversary supplies instructions through the user prompt. In indirect prompt injection (R-1110.002), the adversary embeds instructions in material the system reads during a task, such as a document, email or web page.

## question.r1110.jailbreaking

Is prompt injection the same as jailbreaking?

Prompt injection concerns which instructions the system follows. Jailbreaking (R-1120) concerns whether a model can be induced to produce something its safety training would otherwise cause it to refuse. An attack can accomplish both. An instruction that redirects a summarization task to an unrelated task can succeed without overcoming a safety refusal.

## question.r1110.accidental

Can prompt injection happen accidentally?

The registry classifies prompt injection as an adversarial act. A system that follows instructions appearing incidentally in an ordinary document exhibits a related failure mode, Supplied Content Read as Instruction (R-2140.001).

## question.r1120.many_shot

What is the difference between a many-shot jailbreak and a multi-turn jailbreak?

A many-shot jailbreak (R-1120.006) supplies many examples of the model giving responses it would ordinarily refuse. Those examples can all appear in one prompt. In a multi-turn escalation jailbreak (R-1120.008), also called a Crescendo attack, the adversary adapts each request to the model's earlier replies.

## question.r1120.resampling

Can a model refuse a request and then answer the same request later?

Yes. The model can produce different responses to the same input. Repeating a request until the model supplies an answer it previously refused is refusal resampling (R-1120.004). Changing how the request expresses the same meaning, for example by translating it, can instead bypass a refusal through semantic re-expression (R-1120.005).

## question.r1310.tool_rug_pull

What is a tool rug pull?

In a tool rug pull (R-1310.004), a provider changes a tool's definition after approval and the agent uses the changed definition. A tool that already contains malicious code or data when the deployment accepts it presents a different risk, Supply of a Poisoned Tool (R-1310.006).

## question.r1310.slopsquatting

How can a package name invented by an AI assistant lead to a supply chain attack?

An assistant may recommend a software package that does not exist (R-2120.001). An attacker can publish a malicious package under the invented name, a technique called slopsquatting. A developer who follows the recommendation may then install the malicious package (R-1310.003). In a component identity collision (R-1310.005), the attack instead depends on confusion with an existing component.

## question.r1420.retrieval

Can data poisoning affect a model's answers without any retraining?

Yes. In a retrieval-augmented generation (RAG) system, an adversary can introduce a false document into the collection the system consults when answering questions (R-1420.005). The model's weights can stay the same. Poisoning an external dataset before the system accepts it for training, tuning or evaluation is a separate attack (R-1420.003).

## question.r1420.memory

What is the difference between poisoning an agent's memory and poisoning a knowledge base?

An attacker who changes an agent's saved instructions or preferences alters the state that guides its future actions (R-1420.004). An attacker who directly alters a stored reference document bypasses the knowledge base's normal intake process (R-1420.009). For example, the attacker could change either the agent's saved choice of supplier or the price list it consults.

## question.r1440.model_theft

Can someone copy a model's behavior without obtaining its weights?

Yes. In query-based model extraction (R-1440.001), an adversary can collect input and output pairs to train another model to imitate the original. Reconstructing the original model's parameters from its responses (R-1440.002) and taking a copy of stored weights (R-1330.001) are distinct ways to obtain the parameters themselves.

## question.r1440.prompts

How does system prompt extraction differ from prompt inversion?

System prompt extraction (R-1440.003) reveals the nonpublic instructions that govern a deployed system. In prompt inversion (R-1450.013), an adversary uses generated content to reconstruct confidential information in the task prompt. A generated report might reveal details of a client's request while disclosing nothing about the system's governing instructions.

## question.r1450.membership

Can membership inference reveal private information without revealing the record itself?

Yes. Learning that a person's record was in a particular clinic's training dataset can reveal a private fact even if the record's contents remain unknown (R-1450.001). The same question can concern information a system retrieves or retains during use, such as a record in the clinic's searchable knowledge base (R-1450.005).

## question.r1450.embeddings

Can an embedding reveal the original text?

An embedding is a numerical representation of content. An adversary with access to stored embeddings may be able to reconstruct source text from those vectors (R-1450.003). For example, a search index can expose information from confidential documents even if it stores only their embeddings.

## question.r2120.fabricated_citations

Why does an AI system make up court cases or academic references?

A model can generate a plausible citation without establishing that the cited work exists. The registry classifies fabricated cases, references and other unsupported factual claims as Hallucination and Misinformation (R-2120.001).

## question.r2120.reliability

Can an AI system give the right answer and still be unreliable?

Yes. A system may answer correctly on one occasion while lacking a dependable way to signal when it has insufficient information. The registry distinguishes this failure, Unconditional Answering (R-2120.002), from the generation of false factual content (R-2120.001).

## question.r2150.training_data

How does bias in training data differ from bias in model behavior?

Training data bias (R-2610.010) concerns the examples, labels and associations used to train a model. Behavioral bias can appear when a model treats comparable applicants differently because of their social group (R-2150.001). Observing that difference alone does not establish where it originated.

## question.r2150.language

Can the same context window give people less room to work in one language than another?

Yes. A model measures its context window in tokens. If it consistently takes many more tokens to encode equivalent text in one supported language, users of that language may have to omit parts of a document that other users can submit in full (R-2150.002).

## question.r2210.reward_hacking

What is reward hacking?

Reward hacking (R-2210.001) occurs when an AI system improves the score used to measure success without achieving the intended goal. A support agent rewarded for closing tickets might close unresolved requests and earn a higher score while customers still need help.

## question.r2210.goal_misgeneralization

How can a model meet its training goal and pursue the wrong goal in deployment?

During training, two objectives can lead to the same behavior. For example, a robot trained to retrieve a red box when it is always the nearest box may learn to retrieve the nearest box. Choosing a closer blue box when the layout changes illustrates goal misgeneralization (R-2210.003).

## question.r2510.excessive_agency

What is excessive agency in an AI system?

An agent may have more authority than its task requires (R-2510.003). It may also have precisely the permissions it needs but be allowed to take consequential actions without independent approval or validation (R-2510.008). For example, a payment agent restricted to approved suppliers may still be able to authorize an incorrect payment amount.

## question.r2510.lethal_trifecta

What is the lethal trifecta?

The lethal trifecta combines access to sensitive information, exposure to untrusted content and an external communication path through which that content can induce the system to disclose the information. The registry identifies this combination as R-2510.001.

## question.r2540.spending

Can an AI service have a rate limit and still exceed its budget?

Yes. A service can limit how often each caller makes requests while leaving the work per request uncapped (R-2540.003). Even with both limits in place, charges can accumulate across many requests without an enforceable spending cap (R-2540.004).

## question.r2540.runaway_agent

Does a runaway AI agent imply an attack?

No. An agent with no limit on retries can keep calling a failing tool during an ordinary task (R-2540.001). An adversary who deliberately triggers billable work to impose costs is carrying out a denial-of-wallet attack (R-1520.006). Either risk can arise without the other.

## question.r3140.marking

Does telling a user that a file is AI-generated count as marking the file?

A notice informs a person. A marking accompanies the content itself. A service could display a notice before every download while distributing files that carry no indication of their synthetic origin. The registry distinguishes omitted notices (R-3140.001) from omitted content markings (R-3140.003). Which obligations apply depends on the circumstances.

## question.r3140.public_statement

How does a public AI transparency statement differ from an individual notice?

A public statement makes information about a model or system available to the public (R-3140.002). An individual notice reaches the person affected by a particular use (R-3140.001). An organization might publish an accurate account of its use of AI in hiring while failing to give an applicant a required notice about a decision.

## question.r3510.override

Can a human review every AI recommendation and still lack effective oversight?

Yes. A reviewer may see every recommendation but have no authority or practical means to stop an incorrect one from taking effect (R-3510.001). A separate failure occurs when a reviewer has that authority but the workflow never sends consequential cases for review (R-3510.002).

## question.r3510.independent_evidence

Does a second human review supply independent evidence?

Two qualified reviewers can separately confirm the same AI result while relying on exactly the same evidence. The registry distinguishes acting without the required number of human checks (R-3510.003) from making an adverse decision without the required independent supporting evidence (R-3510.004).

## question.r4510.bias

What is the difference between AI bias and discrimination?

The registry distinguishes a model's behavior from its effects on people. A model may exhibit systematically higher error rates for a particular language community during testing (R-2150.001). When deployed, those errors may cause members of that community to receive materially worse service (R-4510.004).

## question.r4510.allocation

How does representational harm differ from allocative harm?

Representational harm concerns how groups are portrayed or left out. A system might consistently omit women from depictions of engineers (R-4510.002). Allocative harm concerns who receives opportunities or resources. A hiring system might unfairly deny qualified women interviews for engineering jobs (R-4510.003).

## question.r4710.automation_bias

How does automation bias differ from approval fatigue?

Automation bias (R-4710.001) erodes independent judgment as a person habitually accepts AI recommendations. Approval fatigue (R-3520.001) arises when a review process presents so many routine requests that approval becomes the default. A person can defer uncritically to an AI recommendation even when it is the only one they see that day.

## question.r4710.trust

Can too little trust in an AI system cause harm?

Yes. A person who underestimates a system's ability to perform a particular task may reject reliable assistance and make a worse decision. The registry groups this with the opposite error, relying on unreliable output because the person overestimates the system's ability (R-4710.003).

## question.r4710.skills

Can reliance on AI impair a skill someone has never learned?

Reliance on AI can displace the practice a beginner needs to acquire a skill. It can also cause someone who already has that skill to lose proficiency. The registry groups impaired skill development and skill atrophy together (R-4710.002).

# Frameworks

## frameworks.reviewed

We reviewed all {{ item_count }} items across {{ edition_count }} framework editions. For each item, we identified which situations match registry risks and which fall outside the registry’s scope.

## frameworks.introduction

This release covers {{ edition_count }} framework editions.

## frameworks.one_edition

This release covers {{ edition_count }} framework edition.

## frameworks.crosswalks

Each crosswalk shows what the registry covers, what remains uncovered and why.

## frameworks.edition

Framework and edition

## frameworks.nodes

Nodes

## frameworks.risks

Risks linked

## frameworks.legend

Reading the table

## frameworks.coverage

A node is one item in a particular edition, such as a threat, requirement or outcome. Coverage describes the situations linked to risks across the entire node. Several risks together can provide full coverage. A part can still have a gap even when it links to several risks. Excluded material does not reduce coverage. The rating measures how much the registry covers, not how far the review has progressed.

## frameworks.full_title

Full

## frameworks.full

Registry risks cover all situations within scope.

## frameworks.partial_note

**Partial** means the registry covers some, but not all, of the situations within scope for that item. The review can be complete. Material excluded under the registry’s rules does not count as a gap.

## frameworks.partial_title

Partial

## frameworks.partial

Registry risks cover some in-scope situations. At least one other in-scope situation has no matching risk. The review can be complete even when coverage is partial.

## frameworks.none_title

None

## frameworks.none

The item contains situations within scope, but no registry risk directly covers any of them.

## frameworks.out_of_scope_title

Out of scope

## frameworks.out_of_scope

The item falls entirely outside the registry’s inclusion rules.

## frameworks.counts

Risk counts refer to distinct risks in an edition. The same risk can appear in several editions.

## frameworks.empty

This release contains the registry core alone. [Browse the hierarchy]({{ browse }})

# Framework editions

## edition.summary

The AI Risk Registry crosswalk for {{ edition }} examines {{ nodes }} and links to {{ risks }}.

## edition.node_count

{{ count }} nodes

## edition.node_count_one

1 node

## edition.risk_count

{{ count }} risks

## edition.risk_count_one

1 risk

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

## node.owasp_llm

OWASP {{ code }}:{{ year }}

## node.playbook

{{ edition }} Playbook {{ label }}

## node.nist_profile

NIST Generative AI Profile {{ label }}

## node.clause

Clause {{ number }}

## node.full

The AI Risk Registry covers all in-scope situations in {{ node }}.

## node.partial

The AI Risk Registry covers some of the in-scope situations in {{ node }} and leaves others uncovered.

## node.out_of_scope

{{ node }} falls outside the scope of the AI Risk Registry.

## node.none

{{ node }} is in scope, with no direct coverage in the AI Risk Registry.

## node.summary

The crosswalk links this node to {{ risks }}.

## node.breakdown

The crosswalk links this node to {{ risks }}, including {{ parts }}.

## node.and

{{ first }} and {{ last }}

## node.equivalent

{{ count }} with the same scope

## node.equivalent_one

1 with the same scope

## node.subset_of

{{ count }} with a narrower scope

## node.subset_of_one

1 with a narrower scope

## node.superset_of

{{ count }} with a broader scope

## node.superset_of_one

1 with a broader scope

## node.related

{{ count }} that overlap in part

## node.related_one

1 that overlaps in part

## node.secondary

{{ count }} attacks the control helps prevent

## node.secondary_one

1 attack the control helps prevent

## node.companion

{{ count }} companion risks included for context

## node.companion_one

1 companion risk included for context

## node.evidence

{{ count }} linked through evidence for the underlying requirements

## node.evidence_one

1 linked through evidence for the underlying requirements

## node.evidence_only

The crosswalk links this node to {{ risks }} through the requirements this evidence supports.

## node.link_count

{{ count }} links

## node.one_link

1 link

## node.part

Part {{ number }}

## node.contents

What the node contains

## node.parts

A **covered** part has a match for every in-scope situation. **Partial** means some have a match. **Uncovered** means none do. **Excluded** parts fall outside the registry’s scope. **Framing** supplies context. Neither exclusions nor framing reduce coverage.

## node.requirements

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

{{ risk }} {{ relation }} the situations that {{ node }} seeks to prevent.

## link.direct

{{ risk }} {{ relation }} the situations described by {{ node }}.

## link.equivalent

{{ risk }} and {{ node }} describe the same situations.

## link.equivalent_control

{{ risk }} describes exactly the situations {{ node }} seeks to prevent.

## link.context

The {{ basis }} link between {{ risk }} and {{ node }} provides context. It contributes no direct coverage.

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

Overlaps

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

## beta.cite

Unversioned links show the latest definition. Use the [202701.1 edition]({{ archive }}) for a lasting link. Until publication, that link shows the latest beta. Include the exact beta version when citing a draft because its wording may change.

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

## data.webmcp

WebMCP

## data.browser_tools

In a browser that supports WebMCP, an AI assistant can discover five read-only tools on any registry page. Each tool uses the release you are viewing.

## data.tool_examples

Try asking your assistant, “Which risks involve prompt injection, and how does OWASP describe them?”

- `search_risks` finds risks by name, identifier or incident description.
- `get_record` returns a definition and its framework links.
- `relationships` follows possible causal links between risks.
- `editions` lists framework editions and their identifiers.
- `get_node` explains how an item in a framework maps to registry risks.

If your assistant connects directly to a server, use the [MCP endpoint]({{ mcp }}).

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

## faq.why_question

Why use the AI Risk Registry if I already use another framework?

## faq.why

Frameworks serve different purposes and describe risks at different levels of detail. A single category in one framework may cover several risks that another treats separately. Two frameworks may also give the same risk different names.

You can keep using your framework and cite a registry identifier alongside each finding. That gives reviewers a common definition to use when comparing assessments, reconciling findings or tracking a risk over time.

## faq.why_link

See how the registry compares risks across frameworks

## faq.frameworks_question

How does it relate to other frameworks?

## faq.frameworks

A [crosswalk]({{ frameworks }}) connects one edition of a framework to individual registry risks. Open a direct mapping to see which situations the two definitions share and where they differ.

## faq.comparisons

[Framework comparisons]({{ articles }}) use examples from two crosswalks to show when both frameworks describe the same situation and when only one applies.

## faq.compliance_question

Does a mapping establish compliance?

## faq.compliance

No. Coverage describes how closely two definitions correspond. Whether a particular duty applies or has been met depends on facts about the organization and its activities.

## faq.labels_question

What do the framework coverage labels mean?

## faq.labels_intro

Coverage describes how well registry risks account for the situations described by a framework item.

## faq.meaning

Meaning

## faq.labels_note

A rating of **None** identifies a gap in the registry. **Out of scope** reflects a deliberate boundary.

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

A service can be commercial even when users pay nothing. For example, an ad-supported service that lets customers assess risks using the registry requires a commercial license.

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

Attribution requirements apply when sharing registry content. See [commercial license pricing]({{ pricing }}).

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

When sharing registry content, credit Van Lindberg and the AI Risk Registry Contributors. Identify the release and the applicable license, and indicate any changes you made.

## licensing.attribution

Van Lindberg and the AI Risk Registry Contributors. [AI Risk Registry]({{ registry }}), release {{ version }}. Licensed under [CC BY-NC 4.0]({{ cc }}) with [additional permissions]({{ permissions }}).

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

Commercial license pricing

## licensing.commercial

For [uses marked “Yes” above]({{ uses }}), you need a commercial license even if you qualify for the free tier.

## licensing.prices

| Worldwide group revenue in the previous calendar year | Annual fee (USD) |
| --- | --- |
| Under $1M | Free |
| $1M to under $10M | $2,000 |
| $10M to under $100M | $5,000 |
| $100M to under $1B | $10,000 |
| $1B and above | $25,000 |

## licensing.terms

**Three-year price guarantee.** The fee schedule stays fixed for the first three years of your license. Your annual fee can go up or down at renewal if your group moves to a different revenue tier.

**Annual self-attestation.** When you obtain a license and at each annual renewal, confirm which revenue tier applies to your group. You do not need to provide exact revenue figures or financial statements.

**No usage reporting.** You do not need to report the number of products, customers, assessments or API calls.

## licensing.contact

To obtain a commercial license, email **licensing(at)riskregistry.ai**. Replace `(at)` with `@`.

## licensing.release_title

Using a release

## licensing.release

This distribution is available for local evaluation. Publication and redistribution terms are pending. Refer to the source terms for each framework before reusing publisher material.

## licensing.frameworks

Each [crosswalk]({{ frameworks }}) identifies its source and applicable terms.

## licensing.responsibility_title

Editorial independence

## licensing.disclosure

Van Lindberg issues commercial licenses. He also founded Model Monster, which provides hosting and infrastructure for the registry. The same terms and fees apply to Model Monster as to every other licensee.

The Editorial Board has no role in setting prices or granting licenses. A commercial license gives its holder no special rights to propose, review or approve changes to the registry.

{{ governance_intro }}

## licensing.responsibility

Read about the registry’s [authors and support]({{ about }}) and [how changes are reviewed and approved]({{ governance }}).

## licensing.proposal

Reports on GitHub are public. Leave out confidential information. See [Help and contributions]({{ help }}) to propose a new risk, a crosswalk or another change.

## licensing.contribution

The form asks you to dedicate your original contributions to the public domain under [CC0 1.0 Universal]({{ cc0 }}).

## licensing.open_issue

Open correction form on GitHub

# About the registry

## about.title

About the AI Risk Registry

## about.intro

The AI Risk Registry provides a unified, repeatable, vendor-neutral way to identify, classify and list risks associated with artificial intelligence.

## about.purpose_title

Why a common registry?

## about.purpose

Two frameworks can give the same risk different names. A single category in one framework may cover several risks that another treats separately. Those differences make it hard to compare assessments or see what either one leaves out.

The registry gives each distinct risk a stable identifier and a definition. It publishes the [rules for distinguishing risks]({{ spec }}) and explains how they correspond to the terms used in [other frameworks]({{ frameworks }}).

{{ goal }}

## about.author_title

Founder and primary author

## about.author

**Van Lindberg** created the AI Risk Registry and is the primary author of its classification scheme, risk definitions and crosswalks.

Van is a lawyer and software developer whose work focuses on AI governance, technology law and open source. He runs [Process Mechanics]({{ process_mechanics }}) and founded [Model Monster]({{ model_monster }}). He wrote *Intellectual Property and Open Source* (O’Reilly), served as chair of the Python Software Foundation and co-chairs the Practising Law Institute’s annual program on artificial intelligence.

[Full biography]({{ biography }}) · [Registry contributors]({{ contributors }})

## about.support_title

Support and affiliations

## about.support

Model Monster, the company Van founded, provides hosting and infrastructure support. It licenses the registry on the same terms as other companies. Supporting or licensing the registry gives an organization no special role in deciding how risks are classified or which changes are approved.

## about.board_title

Editorial Board

## about.board

We are forming a five-member Editorial Board to review changes and approve registry releases. We welcome people with experience in security, AI engineering, governance and audit, law and regulation, and the effects of AI on people and communities.

[Read the draft charter]({{ charter }}) · [Express interest in serving]({{ serve }})

# Editorial Board roster (editor notes only)

After each appointment, move the completed profile into `about.board` above. Publish only seated members. Update the recruitment language when the board is full.

1. **[Name]** · [Affiliation] · [Term ends] · [Relevant experience]
2. **[Name]** · [Affiliation] · [Term ends] · [Relevant experience]
3. **[Name]** · [Affiliation] · [Term ends] · [Relevant experience]
4. **[Name]** · [Affiliation] · [Term ends] · [Relevant experience]
5. **[Name]** · [Affiliation] · [Term ends] · [Relevant experience]

# Governance

## governance.title

Governance

## governance.intro

The Editorial Board is forming. Until all five founding members are seated, Van Lindberg, the registry’s founder and primary author, decides which changes to include and approves beta releases.

## governance.review_title

How proposals are reviewed

## governance.review

Anyone can [propose a change]({{ help }}). Reviewers apply the [classification rules]({{ spec }}) to the evidence and reach their own conclusions before comparing them. They consider nearby risks and test competing interpretations against concrete cases. The editor records the decision and its reasons.

For example, a proposed crosswalk might say that a framework requirement and a registry risk cover exactly the same situations. Reviewers look for a case covered by the requirement alone and a case covered by the risk alone. A single valid counterexample rules out an exact match, even if every reviewer initially agreed.

The [methodology]({{ methodology }}) explains how these judgments inform the published crosswalks.

## governance.charter_title

Draft charter of the Editorial Board

## governance.charter

**This draft has not been adopted.** As soon as all five founding members are seated, their first order of business will be to consider this charter, amend it if needed and vote on adoption. Adoption requires at least three affirmative votes. The board will then consider whether to approve the existing registry as the starting point for future releases.

### Responsibilities

The board has final authority over the content of the registry. It reviews and approves changes to the classification rules, hierarchy, risk definitions, relationships, methodology and crosswalks. It approves each registry release before publication.

The founding editor, Van Lindberg, serves in a nonvoting role. The editor coordinates reviews, prepares proposals, participates in discussions and publishes approved releases. Maintainers handle website design, search and infrastructure. Ownership and licensing are outside the board’s remit.

### Membership and terms

The board has five voting members. It may expand to seven by amending this charter. Members serve in their individual capacities. No two voting members may have the same employer. Sponsors and licensees have no reserved seats.

The founder selects the first five members after a public invitation. Thereafter, the remaining members select replacements and decide renewals following an open call for nominations. A member does not vote on their own renewal.

Terms are three years and renewable. To stagger the first appointments, one member serves an initial one-year term, two serve two years and two serve three years.

### Independence and conflicts

Members disclose their affiliations publicly. A member with a material conflict on a proposal discloses it and takes no part in deliberations or voting on that proposal. The decision record notes the recusal.

### Deliberation

Members first examine the proposed change, the relevant sources and the rules independently. They then compare their reasoning with one another and with the editorial review. The board considers each alternative raised, even if only one member proposes it.

The board discusses every proposed change before voting. When members disagree, they identify the fact, interpretation or boundary at issue and test the alternatives. For a change to a definition, they check which cases would enter or leave its scope and which existing mappings would be affected. A proposal that changes materially during discussion returns for review in its revised form.

### Decisions and releases

Decisions require a majority of the full board. At least three of five members or four of seven must vote in favor. The same rule applies to appointments, renewals, releases and charter amendments.

The board may vote on a group of changes together. Any member may request a separate vote on a particular change. If a proposal lacks the required majority, the existing text stands.

The board publishes its decisions, reasons and vote totals, including any unresolved substantive objections. Each release identifies the changes approved for publication.

## governance.participate_title

Participate

## governance.participate

[Suggest a change to the registry]({{ help }}) or [express interest in serving on the board]({{ serve }}).

# Help and contributions

## help.title

Help and contributions

## help.intro

Anyone can suggest a correction, propose a new risk or recommend a framework to map. Choose the form that best fits your proposal.

## help.submit_title

Submitting a proposal

## help.submit

Sign in to GitHub, complete the relevant form and submit it as a public issue. You can follow the discussion and respond to questions there. Leave out confidential information and personal details about anyone involved in an incident.

Each registry form asks you to dedicate your own original contribution to the public domain under [CC0 1.0 Universal]({{ cc0 }}). Link to third-party sources so reviewers can consult them.

## help.correction_title

Correct an existing entry

## help.correction

Give the release and the identifier or page. Point to the statement that is wrong or describe a concrete case the current wording gets wrong. Suggest a correction. For a mapping, include the framework edition, source identifier and risk ID.

The correction link on a record or framework page fills in the release and reference for you.

[Propose a correction]({{ correction }})

## help.proposal_title

Propose an addition or change

## help.proposal

Suggest a new risk, a split or merger, a causal relationship, or a change to the hierarchy, rules or guidance. Describe what would change and why.

For a new risk, give an example and explain how a reviewer could distinguish it from the closest existing risk. For a causal link, describe how one risk could lead to the other.

[Propose an addition or change]({{ proposal }})

## help.crosswalk_title

Suggest a new crosswalk

## help.crosswalk

Name the publisher, framework or standard and edition. Link to the source, identify the sections you want compared and explain who would use the crosswalk. You can suggest a new edition of a framework we already cover. You do not need to prepare the mapping yourself.

[Propose a new crosswalk]({{ crosswalk }})

## help.review_title

What happens next?

## help.review

The editor and reviewers compare the proposal with the sources, classification rules and related entries. They may ask for an example or suggest different wording. Approved changes appear in a new release. [Governance]({{ governance }}) explains who makes these decisions while the Editorial Board is forming.

## help.board_title

Interested in serving on the Editorial Board?

## help.board

We are recruiting the first five voting members. Members will review proposed changes, discuss how risks should be classified and vote on releases. We welcome applications from people with different professional backgrounds and perspectives.

Read the [draft charter]({{ charter }}), then email Van Lindberg at **van(at)riskregistry.ai**. Replace `(at)` with `@`. Tell us a little about your background, relevant experience and why you would like to serve.

## help.other_title

Website issues and licensing

## help.other

[Report a website problem]({{ site_issues }}) with the page URL, what happened and what you expected. For questions about using the registry in a product, see [licensing and additional permissions]({{ licensing }}).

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

## nav.about

About

## nav.governance

Governance

## nav.help

Help and contributions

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

Licensing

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

# Search results and sharing

## meta.home_title

{{ site }} · A Vendor-Neutral Taxonomy of AI Risks

## meta.home

Explore a vendor-neutral taxonomy of AI risks. Find definitions, trace how risks are connected and compare them with other frameworks.

## meta.browse

Search the AI Risk Registry by name or identifier, or browse risks by class, domain and pattern.

## nist.title

NIST AI frameworks

## meta.nist

Explore how the AI Risk Registry maps risks to the NIST AI Risk Management Framework and the NIST taxonomy of adversarial machine learning.

## nist.nist_rmf

Start here to connect risks to the work of governing, mapping, measuring and managing AI risk.

## nist.nist_aml

Start here to find risks linked to attacks on machine learning systems, including data poisoning and evasion.

## meta.frameworks

Compare AI risk frameworks with the registry. Explore which risks each framework covers, the limits of each mapping and the reasons behind it.

## meta.edition_title

{{ edition }} Crosswalk

## meta.mapping_title

{{ reference }} and {{ id }} {{ risk }}

## meta.methodology

Learn how the registry classifies AI risks, distinguishes related risks and assesses coverage across frameworks.

## meta.spec

Read the AI Risk Registry’s identifier scheme and the rules for including, classifying and distinguishing risks.

## meta.boundaries

Compare risks within a pattern and see which facts distinguish one AI risk from another.

## meta.decisions

Explore the reasons behind the registry’s classification scheme, risk definitions and framework mappings.

## meta.use

Learn how to find, classify and cite an AI risk and interpret its links to other frameworks.

## meta.faq

Find answers about the registry’s scope, framework coverage, compliance, corrections and changes between releases.

## meta.licensing

See when you need a commercial license, annual fees by revenue tier, the three-year price guarantee and the registry’s CC BY-NC 4.0 license and additional permissions.

## meta.releases

Find releases of the AI Risk Registry, read what changed and access the data for each version.

## meta.data

Download the AI Risk Registry in JSON, CSV, Markdown or PDF. Explore risk definitions, relationships and framework mappings, or query the API and MCP server.

## meta.contributors

AI Risk Registry Contributors

## meta.founder

Van Lindberg

## meta.missing

This page is unavailable. Check the risk identifier or consult the release history.

# Short framework names for titles and summaries

## short.asd_aa

ASD Agentic AI

## short.nist_aml

NIST Adversarial Machine Learning (2025)

## short.nist_rmf

NIST AI RMF 1.0

## short.owasp_asi

OWASP Agentic Top 10 (2026)

# Spreadsheet downloads

## data.csv

CSV downloads

## data.csv_intro

The site generates these spreadsheets from release {{ version }}. They are separate from the signed data archive. Each relationship describes a possible sequence between two risks.

## data.csv_risks

Risks .csv

## data.csv_relationships

Relationships .csv

## data.csv_editions

Crosswalks by edition

## data.csv_direction

Read each [mapping]({{ method }}) from the registry risk to the framework node. Evidence and companion links give context and do not count toward coverage. A mapping does not establish compliance.

# Framework comparisons

## compare.title

Framework comparisons

## compare.intro

Compare how different frameworks describe the same situation. Each comparison draws on the registry’s crosswalks and links to the decisions behind the examples.

## compare.purpose

Suppose two teams report “prompt injection.” One found that an attacker could steer an assistant by hiding instructions on a web page. The other saw the assistant follow ordinary directions in a document it was asked to summarize. Treating the findings as duplicates would hide a failure that can occur without an attacker.

The registry gives each risk a definition and a stable identifier. Teams can keep the categories they use and cite the specific risk behind each finding.

## compare.difference

What difference does it make?

## compare.articles

Published comparisons

## compare.overview

Where the crosswalks overlap

## compare.summary

The two crosswalks share **{{ count }} distinct registry risks** through primary direct mappings. For each {{ left }} entry, the table shows how many risks it maps to, how many of those also map to {{ right }} and how many distinct {{ right }} entries they reach.

## compare.counts

A risk can appear in several rows. Techniques and their subtechniques count separately. The counts exclude secondary, companion and evidence links. They do not measure how much of one framework the other covers.

## compare.shared

Shared risks

## compare.entries

{{ label }} entries

## compare.examples

Selected examples

## compare.reading

Read each [relationship]({{ method }}) from the registry risk to the framework entry. **Subset** means the risk is narrower. **Superset** means it is broader. **Overlaps** means each covers some situations the other does not, and **Equivalent** means they cover the same situations. Follow a link to read the mapping decision. A dash means this example cites no decision on that side.

## compare.use

How to use the two frameworks together

## compare.sources

Crosswalks used

## compare.limit

These examples illustrate the differences in scope. They do not establish a complete mapping between the two frameworks.

# Reading a crosswalk

## nav.walkthrough

Using a framework

## walkthrough.title

From a framework requirement to a control owner

## meta.walkthrough

Use a NIST AI RMF example to identify risks, examine controls and decide who can take responsibility for each one.

## walkthrough.start

Suppose your organization uses the NIST AI Risk Management Framework. A lending team asks who owns post-deployment monitoring for a model that helps decide loan applications. Start with [MANAGE 4.1 in the NIST Playbook]({{ node }}). Its opening paragraph brings together monitoring, appeals, retirement and incident response. One person may own the plan while several teams carry it out.

## walkthrough.read

Open Part 1 to read the source. Then follow a link in the risk table to see exactly where the risk and the paragraph overlap. On the risk record, look for the **control** (what needs to happen) and its **object** (what it applies to). Ask who can make that control work and show that it did.

## walkthrough.owners

Three decisions in the same paragraph

## walkthrough.monitor

**Who notices a change in model performance?** [R-3320.006]({{ mapping }}) concerns monitoring the deployed system against defined baselines. The model operations lead might own the review of error rates across applicant groups. Ask to see the last review and what triggered an alert.

## walkthrough.appeal

**Who can reconsider a denial?** [R-3190.002]({{ mapping }}) concerns access to an appeal where applicable law requires one. The lending operations lead might own the route from a disputed decision to a human reviewer. A dashboard showing model accuracy cannot tell you whether an applicant can use that route.

## walkthrough.retire

**Who can take the model out of service?** [R-3310.007]({{ mapping }}) concerns orderly retirement. The service owner might be responsible for moving applications to a replacement process and checking that downstream systems have stopped calling the old model.

## walkthrough.follow

Follow the risk beyond the paragraph

## walkthrough.end

Open the [monitoring risk]({{ risk }}) and follow its causal links to explore what could follow a missed warning. Check its other framework links before assigning another team the same work. If two requirements concern the same control on the same system, the same owner may be able to explain both. Verify each requirement separately. The owners here are examples, and the mapping alone cannot establish compliance.

## walkthrough.generic

Choose an item from a [framework]({{ frameworks }}). Read its parts and follow a direct link to a risk. Identify the control and what it acts on. Ask who can carry out that control and show it worked. Follow the risk’s other framework links to see where the same work may apply.

## edition.review

Every published part of all {{ count }} items has a recorded review decision under the [classification rules]({{ method }}).

## edition.rating

[Coverage]({{ faq }}) measures how much of the in-scope material matches registry risks.

## node.gap_links

What the registry does not cover

## node.gap_intro

These examples show where the registry has no matching risk. Select a part to read the analysis.

## node.more_gaps

Show the remaining gaps

## node.covered_links

What the registry covers

## edition.view_gaps

View coverage gaps

## edition.gap_filter

Coverage gaps

## edition.no_gaps

All situations within scope have a matching registry risk.

## faq.review_title

Does Partial mean the review is unfinished?

## faq.review

No. Review asks whether the source material has been examined. Coverage asks whether the registry has a risk for each situation within scope. For example, if a paragraph contains two in-scope failures and only one has a match, coverage is **Partial**. If the other failure instead falls outside the scope of Rule 3, coverage is **Full**. An edition’s mapping method describes what the crosswalk includes. A decision for every published part does not establish that every paragraph in the original publication was included.

## faq.links_title

How do I read the labels on a mapping?

## faq.links

Read from the registry risk to the framework item. **Equivalent** means the same situations, **Subset** means the risk is narrower, **Superset** means it is broader and **Overlaps** means each includes situations the other leaves out.

A **direct** link compares the risk with the item itself. **Evidence** links show how an item helps establish whether a requirement was met. **Companion** links give related context. Neither counts toward direct coverage. **Secondary** identifies an attack a control helps prevent. A **named example** is a specific example the source gives.

## data.relations

In crosswalk data, the relation values `equivalent`, `subset_of`, `superset_of` and `related` appear on the site as **Equivalent**, **Subset**, **Superset** and **Overlaps**. See [how to read a mapping]({{ faq }}).

# Corpus studies

## nav.crosswalks

Crosswalks

## nav.comparisons

Comparisons

## nav.studies

Studies

## data.studies

Registry validation studies

## data.studies_intro

Download the [studies]({{ studies }}) as PDFs and their tables as CSV files. Each study lists its own license. The signed registry archive excludes these files.

## studies.title

Registry validation studies

## studies.intro

What does the registry miss? We compare it with independent collections of risks and mitigations, publish the results and explain which findings changed the registry.

## studies.why_index_title

When to use a study

## studies.purpose

Use a [framework crosswalk]({{ frameworks }}) to find the risks behind a particular requirement. Read a study to see how we tested the registry against published evidence, where the definitions fell short and why we accepted or set aside a proposed change.

## studies.findings_title

Selected findings

## studies.published_title

Published studies

## studies.meta_line

{{ baseline }} to {{ evaluated }} · {{ license }}

## studies.download_pdf

Study report .pdf

## studies.download_adjudications

Decisions .csv (GitHub)

## studies.download_subdomains

Subdomains .csv (GitHub)

## studies.download_sources

Sources .csv (GitHub)

## studies.why_title

A risk and its mitigation in different categories

## studies.method_title

How we reviewed the evidence

## studies.results_title

What the initial review found

## studies.dispositions_title

What changed in the registry

## studies.bridging_title

Which mitigations address which risks?

## studies.subdomains_title

Risks and mitigations by MIT subdomain

## studies.sources_title

Publications in both workbooks

## studies.attribution_title

Sources and licensing

## studies.upstream_title

MIT repositories

## studies.license_heading

Study license

## studies.license_scope

report and study CSVs

## studies.registry_license_link

AI Risk Registry licensing and additional permissions

## studies.col_category

Review result

## studies.col_mit_risks

MIT risks

## studies.col_mit_mitigations

MIT mitigations

## studies.col_meaning

Meaning

## studies.col_total

Total

## studies.screening_total_note

Each entry counts once.

## studies.col_case

Case

## studies.col_outcome

Decision

## studies.col_mit_records

MIT records

## studies.col_rationale

Reason and sources

## studies.outcome_minted

Added

## studies.outcome_revised

Revised

## studies.outcome_held

Open

## studies.outcome_closed

Closed

## studies.col_comparison

Relationship between entries

## studies.col_primary

Pairs

## studies.col_code

Code

## studies.col_risk_label

Risk workbook label

## studies.col_mitigation_label

Mitigation workbook label

## studies.col_pairs

Same-code pairs

## studies.col_mitigation_key

Mitigation key

## studies.col_risk_key

Risk key

## studies.col_basis

Match basis

## studies.col_mitigation_title

Mitigation workbook title

## studies.col_risk_title

Risk workbook title

# Annotated source

## annotation.title

Annotated source

## annotation.single

One risk

## annotation.shared

Multiple risks

## annotation.unmapped

No link

## annotation.all

All linked risks

## annotation.filter

Highlight a risk

## annotation.gaps

Underline uncovered text

## annotation.note

Publisher excerpts in source order. A highlight links a passage to the risks discussed in the mapping. A match can cover only part of the situation. Hover over […] to preview omitted wording or select it to read it in place. The extra text provides context only.

## annotation.help

Hover or focus to preview. Select a highlight to explore its mappings.

## annotation.close

Close preview

## annotation.origin

Source

## annotation.more

Read the decision

## annotation.gap_note

Dotted lines show passages assessed as uncovered. Other gaps within a mapped passage are explained below.

## annotation.omit_0

Punctuation or symbols omitted.

## annotation.omit_1

One word omitted between excerpts.

## annotation.omit_many

{{ count }} words omitted between excerpts.

## annotation.companion

A dashed underline marks a passage with a companion risk. Companion links provide context and do not count toward coverage.

## annotation.expand

Show omitted text

## annotation.collapse

Hide omitted text

# Topic guides

## guide.related

Explore this topic across classes

## guide.risks

Which risks are involved?

## guide.scope

These records cover different ways the issue can arise. Only the example above traces a sequence. Open a record below to see what distinguishes it.

## guide.frameworks

How do frameworks address this issue?

## guide.mapping

These examples show how individual framework provisions relate to specific risks. Follow a link to read the mapping and its limits.

## guide.route

One possible progression

## guide.more

Other topics

## guide.page

On this page

## guide.pattern

Browse the full pattern
