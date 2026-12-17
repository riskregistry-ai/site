# Framework comparison

## title

OWASP LLM Top 10 2026 and MITRE ATLAS

## left

OWASP

## right

ATLAS

## intro

OWASP groups risks to LLM applications by what can go wrong. MITRE ATLAS describes techniques an adversary can use against AI systems.

## scope

Consider a document summarizer that follows instructions in the documents it reads. An OWASP review can identify the exposure during design. If an attacker plants those instructions, ATLAS helps an investigator describe the attack.

## highlight.injection

One name can describe several risks.

## example.injection

When does prompt injection describe an attack?

An attacker puts instructions on a web page. When a reader asks for a summary, the model follows the instructions on the page instead. OWASP calls this **Prompt Injection** (LLM01).

ATLAS distinguishes a **Direct** injection (AML.T0051.000), where the attacker supplies the prompt, from an **Indirect** one (AML.T0051.001), where the instructions arrive through another source. The web page is one such source. The attacker could also put the instructions in an image or a video frame.

The distinction matters when the model follows a direction that a user accidentally pasted into a document. That behavior also fits LLM01. It shows that the model can mistake supplied content for instructions. On its own, it tells us nothing about an attacker.

## decisions.injection

LLM01 R-1110.001 AML.T0051.000
LLM01 R-1110.002 AML.T0051.001
LLM01 R-1130.002 AML.T0051.001
LLM01 R-1130.004 AML.T0051.001
LLM01 R-2140.001 -

## highlight.poisoning

One framework’s definition can be broader than another’s.

## example.poisoning

Does poisoning require retraining the model?

An attacker slips a false policy document into a collection that a retrieval-augmented generation (RAG) system indexes. The system retrieves the document to answer later questions. The model’s weights never change.

ATLAS calls this **RAG Poisoning** (AML.T0070). The registry risk is broader because other retrieval systems can also ingest poisoned records. OWASP’s **Data and Model Poisoning** (LLM05) is broader still. It also covers an attacker feeding false ratings into an automated retraining process that uses no retrieval system.

## decisions.poisoning

LLM05 R-1420.005 AML.T0070
LLM05 R-1410.001 -

## example.supply_chain

Does a supply chain risk imply a compromise?

An attacker replaces the model bundled with a mobile application and redistributes the app with its original name and interface. The substitution falls within both OWASP **Supply Chain** (LLM04) and ATLAS **AI Supply Chain Compromise** (AML.T0010).

Now consider a team that keeps the genuine model in service after the supplier ends support. The team still has a supply chain exposure under LLM04. The end of support alone gives no reason to conclude that anyone tampered with the model.

## decisions.supply_chain

LLM04 R-1310.012 AML.T0010
LLM04 R-1310.001 AML.T0010
LLM04 R-1310.006 AML.T0010
LLM04 R-1310.007 AML.T0010
LLM04 R-3310.008 -

## highlight.obfuscation

A shared risk identifier does not make two framework entries equivalent.

## example.obfuscation

Can two entries share a risk and describe different events?

In an OWASP prompt injection example, an attacker disguises instructions in an email. They pass the email filter and remain legible to the model. In ATLAS **Corrupt AI Model** (AML.T0076), an attacker alters a malicious model file so that it passes a model scanner while its payload still runs when the file loads.

Both illustrate **Obfuscated Payloads**. What they share is a way of evading inspection. Evidence of prompt injection through email gives no reason to conclude that anyone corrupted a model file.

## decisions.obfuscation

LLM01 R-1430.003 AML.T0076

## use

Start with the facts of the case. Use the OWASP category to identify the exposure. If there is evidence of an attack, look for the ATLAS technique that describes the observed behavior.

Before citing both, check the situations each mapping includes and leaves out. In the mobile app example, model substitution supports both citations. Continued use of an unsupported model supports the OWASP citation alone.
