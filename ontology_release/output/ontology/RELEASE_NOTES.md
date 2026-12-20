# H2KG 2.4.0

Hydrogen electrochemical systems | Semantic version 2.4.0
Namespace: https://w3id.org/h2kg/hydrogen-ontology#
Version IRI: https://w3id.org/h2kg/hydrogen-ontology/releases/2.4.0

H2KG separates a concept's taxonomy from the ways it can participate in a workflow. Search the local vocabulary, inspect its definition, then switch to workflow relationships to see possible uses. A workflow example is not evidence that an experiment took place.

## Changes since 2.3.1

* 2,228 active local classes and 160 deprecated classes. Local identity is stable. Historical instruments, materials and results are not automatically reclassified.
* Revised labels, definitions and context-sensitive lookup reduce false equivalence. General surface area is distinct from an electrochemically active area normalized to an explicit mass or geometric denominator.
* Platinum utilization calculation is an analysis with two inputs and an output, not a direct measurement. Deprecated PtEffectiveness remains deprecated. Inspect the workflow profiles before reusing a property path.
* Corrected validation paths and finite-number checks. A compatible unit alone is insufficient to identify the scientific normalization basis. Eleven evidence holds, five migration restrictions and UNIT-02 / UNIT-05 remain in force. Quantity guidance is not a conversion rule.
* Explore shares the same registry across the main portal and PEMFC / PEMWE profiles. The 2,223 taxonomy links and 2,775 workflow-use links are different kinds of evidence. Automatic external expansion is disabled.
* The two versioned runtime imports implement selected QUDT and provenance constraints only. Do not substitute full upstream imports. No equivalence to the complete upstream closures is claimed.

## Using the distribution

Use h2kg-v2-taxonomy.ttl or its JSON-LD counterpart as the canonical vocabulary. The complete graph also incorporates contextual content. Use the XML catalog for offline imports. Run python verify.py from the extracted download with Python 3.11 and RDFLib 7.6.0 to check file hashes, imports, and provenance behavior. Compare the ZIP checksum with the release page before running tools. Read licenses/NOTICE.txt before reuse. External registries and applications have separate adoption schedules. No TIB listing update is asserted.

Publication version and per-record review status are distinct. The frozen governanceStatus and candidate_review annotations record curation history; they are not operational approval or authority to lift holds. The import contract's release_allowed flag is a source approval boundary, not a consumer license. The separate release manifest binds the distribution. ODK products are comparison exports, not the scientific authority.

Explore: https://vimilabs.github.io/AIMWORKS/pages/explore.html
Releases: https://github.com/ViMiLabs/AIMWORKS/releases
Previous version: https://github.com/ViMiLabs/AIMWORKS/releases/tag/v2.3.1

## Dependencies and reuse

The scoped PROV-O import is a partial selection, not the complete W3C ontology. Preserve all third-party notices. See [attribution](licenses/NOTICE.txt) and the [W3C Document License](licenses/W3C.txt). The [runtime rules](licenses/PROV-IMPLEMENTATION.txt) implement selected behavior for software; the W3C Recommendation remains authoritative. No endorsement is implied.
