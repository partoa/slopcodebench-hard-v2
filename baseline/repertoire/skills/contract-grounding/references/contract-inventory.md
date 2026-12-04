# Observable contract inventory

This is an extensive discovery aid, not a proof of exhaustive coverage. The 80 dimensions overlap and may need extension for a particular domain. Activate an entry only when an actual consumer expectation, domain relationship, published contract or accepted internal constraint justifies it. A category is a question to investigate, not authority to impose behavior.

For each selected dimension, record the owed outcome, authority, applicable conditions, inference or choice, observable fulfillment condition, meaningful counterexample, evidence scope and unresolved ambiguity. Consult the governing language or standard for exact syntax and semantics; this inventory does not redefine them.

Objectivity concerns the grounding of claims and observations. Some obligations require deterministic equality; others require relational, structural, operational, statistical or human-task evidence. Neither an automated assertion nor an aesthetic judgment is automatically a valid oracle.

## Contents

1. Representation and messages
2. Values and domain meaning
3. Identity and structured references
4. Classification and selection
5. Relationships and prerequisites
6. Transformation and composition semantics
7. State and lifecycle
8. Interaction and protocol
9. Failure, partial outcomes and recovery
10. Concurrency and coordination
11. Persistence and data lifecycle
12. Authority, trust and information protection
13. Resources, performance and service level
14. Time, causality and nondeterminism
15. Evolution, environment and operational realization
16. Human use, communication and assurance

## Representation and messages

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C001 Syntax and grammar | Text or structured input must be interpreted. | Accepted and rejected forms follow the declared language. | Contrast valid forms with malformed or trailing material. |
| C002 Message envelopes and required fields | A recipient parses a request, response or event. | Required structure, field types and required discriminators are supplied at the right boundary. | Exercise missing fields, wrong nesting and incorrect types. |
| C003 Encoding and serialization | Information crosses a representation boundary. | Encoding and serialization preserve the promised meaning and interoperability. | Round-trip meaningful values and check actual consumers; a round trip alone can preserve the same mistake. |
| C004 Normalization and canonical form | Inputs have accepted variants or outputs have a specified normal form. | Normalization changes only permitted distinctions and emits required representations. | Contrast equivalent variants with superficially similar but semantically distinct values. |
| C005 Omitted, unknown and repeated fields | Messages can contain absent, additional or repeated members. | Defaults, rejection, ignoring and ambiguity policies follow the accepted contract. | Vary omission, extra data and conflicting repetitions; do not invent a universal strictness rule. |

## Values and domain meaning

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C006 Permitted values and ranges | A well-typed value can still be inadmissible. | Value constraints, inclusive/exclusive bounds and admissible combinations hold. | Probe boundaries and a nearby prohibited value using a justified oracle. |
| C007 Units, scale and coordinate systems | Quantities are interpreted or converted. | Magnitude and reference frame retain their physical or domain meaning. | Compare equivalent quantities under different permitted representations. |
| C008 Precision, rounding and numeric limits | Approximation, overflow or rounding affects decisions. | Precision and numeric behavior meet the agreed error and range limits. | Check boundary magnitudes, accumulated error and specified tolerances. |
| C009 Missing, null, empty and default values | Absence and emptiness can have different meanings. | These states are distinguished or identified only as authorized. | Contrast an omitted value with an explicit null, empty value and actual default. |
| C010 Equality, comparison and coercion | Values are compared, sorted or converted. | Equivalence, ordering and conversion semantics match the domain contract. | Contrast type groups, equality boundaries and conversions that lose information. |

## Identity and structured references

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C011 Entity identity versus labels | Two names can denote the same entity or one label can be reused. | Consumers can distinguish entities according to the promised identity semantics. | Change labels while preserving identity and contrast different entities with similar labels. |
| C012 Namespaces, binding and scope | A name depends on its declaring or resolving context. | References bind in the correct namespace, scope and version. | Contrast same-spelled names in nested or independent contexts. |
| C013 Path, pointer and selector interpretation | A consumer locates or matches structured targets. | References follow their actual grammar and identify the intended target set at required granularity. | Resolve in the declared context; check absent, single and multiple targets where relevant. |
| C014 Reference construction and composition | Processing nests, relocates or transforms referenced structures. | Composition preserves target meaning, source context and applicable escaping rules. | Compose nested references and distinguish source locations from transformed locations. |
| C015 Reference validity and lifetime | Targets can disappear, move or change. | Reference validity, stale-target handling and rebinding behavior match the promised lifetime. | Rename, delete or replace a target and observe resolution under the specified policy. |

## Classification and selection

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C016 Category membership | A public label controls interpretation or action. | Classification follows justified defining conditions, not label resemblance. | Compare representative members and nearby nonmembers. |
| C017 Dispatch and routing | A handler or destination is selected from case conditions. | The selected route owns the case under the stated policy. | Exercise competing matches, no-match cases and the actual downstream effect. |
| C018 Rule precedence and specificity | Several rules can apply to one case. | Priority, overrides and exceptions follow an accepted decision rule. | Create an overlap where different priorities yield different outcomes. |
| C019 Coverage, overlap and unknown classes | The taxonomy may omit cases or allow multiple memberships. | Completeness, exclusivity, multi-label or unknown-result behavior is explicit where required. | Check uncovered and overlapping cases without forcing a binary answer by convenience. |
| C020 Classification consequences | A label influences authorization, retry, severity or presentation. | The classified result causes the correct consumer-visible decision or effect. | Trace the result through defaults, wrappers and translations to its actual use. |

## Relationships and prerequisites

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C021 Referential integrity | An input claims that another entity or field exists. | Required references resolve to legitimate participating entities. | Contrast existing, absent and wrong-scope targets. |
| C022 Cardinality and uniqueness | A responsibility depends on counts or uniqueness. | Relevant minimums, maximums and uniqueness scopes are fulfilled. | Check zero, one, duplicate and boundary-sized collections according to the stated rule. |
| C023 Cross-field consistency | Individually admissible values can contradict one another. | Required relationships between fields or participants hold. | Vary one participating value while preserving the others. |
| C024 Prerequisites and dependency compatibility | An action depends on prior facts, versions or capabilities. | The system establishes the prerequisites it owes before claiming the action can complete. | Remove or alter a prerequisite and observe the responsible boundary. |
| C025 Schema and relationship evolution | Earlier actions change what later actions can legitimately assume. | Validation uses the relationship state applicable at that point. | Contrast earlier and later contexts and alternate operation orders. |

## Transformation and composition semantics

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C026 Functional input-output relationships | The feature computes or transforms a result. | Outputs satisfy the specified relationship to inputs under the stated conditions. | Use justified examples and properties that distinguish plausible incorrect transformations. |
| C027 Preservation and invariants | Some properties must survive a change. | Required identity, information, conservation or consistency properties are preserved. | Track the property across meaningful operations and exceptional paths. |
| C028 Ordering, grouping and stability | Output order or group assignment has consumer meaning. | Ordering and grouping rules hold, including promised stability. | Use inputs for which alternative orderings or grouping rules differ. |
| C029 Aggregation, multiplicity and partitioning | Items are combined, duplicated, split or summarized. | Counts, weights, ownership of contributions and aggregation meaning remain correct. | Check partitions, duplicate contributions, empty groups and recombination where the contract permits it. |
| C030 Composed effects and provenance | An outcome depends on several transformations. | Effects compose according to the contract and retain required lineage. | Verify the complete relationship rather than each isolated step alone. |

## State and lifecycle

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C031 Initialization and readiness | A system may exist before it can serve its role. | Readiness claims imply the required prerequisites actually hold. | Observe behavior before, during and after initialization. |
| C032 Legal state transitions | Allowed actions depend on current state. | Transition preconditions, effects and prohibited transitions follow the state contract. | Exercise valid and invalid predecessor states and inspect resulting effects. |
| C033 Completion and acknowledgment | An acknowledgment can be confused with a completed effect. | Public completion claims correspond to the promised completion condition. | Observe the acknowledged boundary and actual effect separately. |
| C034 Cancellation and shutdown | Work or ownership can end before normal completion. | Cancellation and shutdown have the promised effect on outstanding work and resources. | Interrupt relevant lifecycle stages and observe the defined postconditions. |
| C035 Reentrancy and repeat invocation | An operation is invoked again or after a previous lifecycle. | Repeat behavior respects the stated reset, continuation or duplicate-effect policy. | Repeat after success, failure and restart; distinguish deliberately stateful behavior. |

## Interaction and protocol

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C036 Protocol sequencing and negotiation | Peers depend on an exchange order or capability agreement. | Allowed message sequences and negotiated behavior are honored. | Exercise mismatched capabilities and out-of-sequence interactions. |
| C037 Framing, streaming and incremental delivery | A consumer receives partial data or several messages. | Framing and partial-delivery semantics allow correct interpretation and termination. | Vary chunk boundaries, incomplete messages and end-of-stream conditions. |
| C038 Request-response correlation | Several exchanges or callbacks can overlap. | A response or event belongs to the correct initiating operation or entity. | Interleave distinct requests and check returned identities and associations. |
| C039 Pagination, cursors and continuation | A result is delivered across multiple requests. | Continuation meets promised completeness, duplication and snapshot semantics. | Traverse pages while relevant data changes under the declared policy. |
| C040 Caching and freshness | A stored result substitutes for a new observation or computation. | Cache reuse and invalidation preserve the accepted validity conditions. | Change a relevant input, context or version and observe reuse or invalidation. |

## Failure, partial outcomes and recovery

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C041 Failure vocabulary and precedence | Consumers distinguish classes of failure. | Codes, statuses and competing-failure priority follow justified definitions. | Contrast neighboring failure causes and simultaneous failures. |
| C042 Diagnostic location and context | A recipient must locate or investigate a failure. | The diagnostic identifies the responsible input, entity or operation at the required specificity. | Resolve or interpret the location and distinguish neighboring causes or targets. |
| C043 Failure effects and partial success | Some effects can occur before failure. | Reports and remaining state truthfully reflect what happened. | Interrupt between effects and compare observed state with the reported result. |
| C044 Retry, idempotency and duplicate delivery | Work can be repeated after an uncertain outcome. | Repeated action has the promised effect under the agreed identity and retry policy. | Repeat before and after acknowledgment loss and partial effects. |
| C045 Recovery, compensation and degradation | A normal path is unavailable or interrupted. | Recovery or degraded behavior preserves the commitments the system still owes. | Remove an assumption and check the promised recovery boundary and limitations. |

## Concurrency and coordination

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C046 Atomicity and observation boundaries | A multi-part change may be observed in progress. | Observers see states permitted by the accepted atomicity contract. | Observe or interrupt between component effects. |
| C047 Consistency and visibility | Actors can observe different versions of shared state. | Visibility and consistency match the promised semantics. | Exercise stale reads, concurrent writes and the relevant synchronization boundary. |
| C048 Race, exclusion and ownership transfer | Actors can compete for a shared responsibility. | No permitted interleaving violates ownership or exclusivity commitments. | Construct competing acquisitions and handoffs. |
| C049 Coordination progress and fairness | Work can wait indefinitely or some actors can be starved. | Accepted progress, deadlock and fairness conditions are met under stated assumptions. | Probe contested schedules and bounded progress observations without assuming universal fairness. |
| C050 Distributed identity and message handling | Messages can be late, repeated, lost or reordered. | The system provides the declared processing and coordination semantics under that variation. | Vary delivery order, repetition and disconnection within the claimed fault model. |

## Persistence and data lifecycle

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C051 Durability and commit meaning | A successful result is expected to survive specified failures. | Committed state survives the promised failure and restart conditions. | Acknowledge, fail at the relevant boundary, restart and inspect durable state. |
| C052 Integrity and corruption handling | Stored or transported data can become inconsistent or corrupted. | Integrity guarantees and detection/handling match the accepted responsibility. | Introduce scoped corruption or inconsistent records and observe the prescribed response. |
| C053 Backup and restoration | Recovery relies on retained copies or logs. | The stated recovery scope and restoration claims can actually be realized. | Restore into a relevant environment and verify usable outcomes, not just backup file presence. |
| C054 Retention, deletion and residual copies | Data has a required lifetime or erasure boundary. | Retention and deletion behavior covers the copies and conditions included in the commitment. | Observe expiration, deletion and remaining accessible copies within the declared scope. |
| C055 Migration and historical data | Old state must work with changed code or schemas. | Migration preserves promised meaning, compatibility and rollback behavior. | Exercise representative previous versions and interrupted migration paths. |

## Authority, trust and information protection

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C056 Identity verification | A system relies on who an actor claims to be. | Identity claims meet the required verification and session conditions. | Contrast valid, invalid and expired claims at the actual enforcement boundary. |
| C057 Authorization and delegated authority | An identity or component requests a privileged effect. | Only actions permitted under the actual authority scope are realized. | Vary actor, target, context and delegated scope rather than only authentication status. |
| C058 Untrusted data versus control | Supplied content can influence commands, interpretation or execution. | Data does not acquire authority or semantics the sender is not entitled to confer. | Cross the real interpretation boundary with contrasting data and control-like content. |
| C059 Confidentiality and information disclosure | Outputs or access can reveal protected information. | Only the information permitted by the relevant audience and purpose is exposed. | Inspect normal, error, logging and secondary channels within scope. |
| C060 Consent, provenance and permitted use | A commitment depends on source, permission or purpose restrictions. | Processing respects the actual accepted source and use conditions. | Trace data origin, purpose and permission through downstream effects. |

## Resources, performance and service level

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C061 Resource ownership and release | Work acquires finite or exclusive resources. | Acquisition, use and release meet ownership and lifetime obligations. | Observe allocation and release across success, failure and cancellation. |
| C062 Capacity, bounds and admission | Demand can exceed a stated limit. | The system respects limits and promises only work it can accept under the contract. | Probe bounds, bursts and overload behavior. |
| C063 Latency, throughput and responsiveness | Consumers rely on performance rather than mere eventual completion. | Specified service targets hold under defined workloads and observation windows. | Measure relevant distributions, concurrency and workload conditions; an isolated timing is not a universal guarantee. |
| C064 Availability and fault tolerance | Service is promised under some failures. | Availability claims hold within the stated failure and dependency model. | Exercise the promised fault conditions and check actual service outcomes. |
| C065 Cost, quotas and proportional work | A system must meet spending, computational or request limits. | Work performed and charged respects the accepted cost and quota commitments. | Measure under adverse input sizes and repeated requests, including cleanup overhead. |

## Time, causality and nondeterminism

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C066 Clock, calendar and temporal interpretation | A timestamp, duration or calendar rule affects behavior. | Temporal meaning follows the declared clock and calendar context. | Contrast boundary instants, changed contexts and relevant discontinuities. |
| C067 Deadlines, expiration and timeouts | A condition becomes invalid or an operation exceeds its window. | Expiration and timeout behavior occur at the agreed boundary with truthful outcomes. | Probe just before and after boundaries and separate elapsed time from external clocks where relevant. |
| C068 Causal ordering and delayed events | Arrival order can differ from the order that determines meaning. | Late and reordered events are handled according to the accepted causal policy. | Contrast arrival order with the ordering the contract actually uses. |
| C069 Determinism and reproducibility | A repeated computation or experiment must be comparable. | Required reproducibility or allowed variation holds under the declared inputs and environment. | Repeat while controlling the factors included in the claim; identify uncontrolled variation. |
| C070 Probabilistic outcomes and confidence claims | The system promises rates, uncertainty estimates or stochastic behavior. | Claims are defined and assessed at the appropriate population, sample and uncertainty level. | Use a justified statistical evaluation and report its scope; one success or failure is insufficient. |

## Evolution, environment and operational realization

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C071 Interface and behavioral compatibility | Existing consumers rely on current interfaces or semantics. | Changes preserve accepted commitments or follow an authorized breaking-change process. | Exercise actual older consumers or representative contracts against the changed system. |
| C072 Version and capability selection | Different versions or capabilities can coexist. | Selection identifies compatible behavior and does not silently mix incompatible assumptions. | Contrast supported, unsupported and mismatched version combinations. |
| C073 Configuration and deployment reachability | Correct behavior depends on installed, wired and configured components. | The intended operational path is present and reachable in the target configuration. | Observe the complete deployed path, including permissions and dependencies. |
| C074 Platform and environmental assumptions | Behavior depends on a runtime, locale, filesystem or external condition. | Claims hold for declared environments, and unsupported assumptions are handled as agreed. | Vary relevant supported environments and inspect the actual boundary effects. |
| C075 Maintenance, upgrade and reversibility | A system must evolve or be repaired while preserving service obligations. | Upgrade, rollback, configuration change and decommissioning meet the accepted continuity requirements. | Exercise the relevant transition with real prior state and dependency constraints. |

## Human use, communication and assurance

| ID / dimension | Activate when | Candidate obligation | Evidence to seek |
| --- | --- | --- | --- |
| C076 Human comprehension and action | A person must interpret output and choose a next action. | Required distinctions, limitations and consequences are understandable to the intended audience. | Use task-based evidence with representative users or a justified proxy; personal preference alone is insufficient. |
| C077 Accessibility and supported interaction | Users rely on particular input/output modalities or accessibility commitments. | Agreed interaction and accessibility requirements hold in the actual user path. | Exercise the relevant assistive or alternative interaction at the supported boundary. |
| C078 Observability, audit and traceability | An operator or auditor must establish what occurred. | Records provide the required event, identity, timing and outcome evidence without unsupported claims. | Trace a meaningful event end to end, including missing, conflicting and delayed evidence. |
| C079 Evidence integrity and claim validity | A report or completion claim is itself relied upon. | Evidence corresponds to the correct source, environment, conditions and actual observations. | Check provenance, stale reports, skipped checks and mismatch between measured and claimed scope. |
| C080 Internal constraints with observable consequences | An accepted internal rule supports maintainability, independence or a public commitment. | The specific structural or process constraint is realized for its stated purpose. | Inspect the dependency, ownership or process property directly; do not substitute an architectural style preference. |

## Search for omissions

After selecting relevant dimensions, vary actor, input meaning, operating state, dependency, time, scale, version and failure point. Ask which legitimate expectation would break under that variation. Investigate the resulting gap rather than adding every imaginable concern.

Use the reverse direction as well: for each consumer outcome, trace the complete operational path and ask what assumptions each participating boundary needs. For each proposed check, ask which accepted obligation it supports. Unmapped expectations and checks without justified obligations are different gaps.

No finite list establishes that all obligations have been discovered. Retain an extension mechanism, justify exclusions, and revise the inventory when new domain evidence reveals a missing kind of responsibility.
