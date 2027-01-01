---
title: TSMS Decision-Resolution Consumer
---
# TSMS Decision-Resolution Consumer

TGA's decision-resolution consumer is an additive executable test of TSMM v0.26.0 semantics using TIS v0.16.0 portable record shapes. It does not alter the previously accepted golden path, TGA v0.13.0 release, or authority boundaries.

Run `python3 scripts/validate_decision_resolution_consumer.py` or `make validate`. The latter also exercises the repository-module invocation (`python3 -m scripts.validate_decision_resolution_consumer`). The canonical gate checks two canonical states, chronology boundary cases, and adversarial mutations through the exact `consume` function. Unsupported change categories, inconsistent authority-change declarations, missing provenance, missing evidence, and peer/workflow progression cannot produce `resolved`.

The documented `consume(record)` entry point validates the exact vendored TIS Draft 7 schema, including URI/date-time formats, before checking chronology and semantic consistency. Install `requirements.txt`; absent format handlers prevent startup. Invalid records return `indeterminate`; no caller-side validation convention is required. The schema is copied from TIS main commit `86ebef5045aa20c272805769530c1ab52a30b788`; the chronology predicate is the proposed TIS #34 successor profile (see the pinned-source note in `validation/tsms/tis/README.md`). This tightens classification of malformed or contradictory evidence without changing the historical release. Repair at source or retain as indeterminate.

**Crucial limitation:** `resolved` classifies modeled evidence only. It does not authenticate an authoritative source, verify historical completeness, establish valid authorization or admit a material effect. A producer string, evidence URI, or `observed_at` is not cryptographic proof or competent authoritative recording. Runtime authority and external policy remain separately enforceable.

The coordinating TSMS gate must fetch and validate canonical TSMM invariants, the TIS schema, and this actual consumer from pinned commits, including negative cases. Local fixtures cannot assert independent interoperability. This research-implementation increment alone does not authorize a TGA or TSMS release.
