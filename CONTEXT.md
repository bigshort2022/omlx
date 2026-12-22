# oMLX delegation

Delegation assigns bounded work to a resident local model. The parent remains responsible for the outcome of the larger workflow.

## Language

### Work and authority

**Delegation job**: A finite set of approved logical tasks belonging to one parent and sharing a deadline and cumulative allowances.

**Logical task**: One independently checkable assignment with fixed input scope and at most one inference attempt. A new submission of the same assignment is not new work.

**Invocation**: One submission of a logical task, including a submission refused before inference.
_Avoid_: Attempt

**Execution authorization**: Single-use permission to attempt one logical task under a particular policy. Neither job membership nor a qualified model grants this permission.
_Avoid_: Standing access

**Inference attempt**: The computation beginning at the first model forward, including prompt processing. Continuing intact progress is part of the same attempt; replaying lost progress is not.

**Task contract**: The versioned definition of acceptable inputs, outputs, coverage, verification and resource limits for one class of work.

**Qualification manifest**: Evidence of which exact configuration passed which checks, for what scope and how long. It is not permission to run work.

**Opportunistic capacity**: Qualified compute available within a demonstrated interference limit for higher-priority work.
_Avoid_: Idle GPU

### Evidence and outcomes

**Evidence package**: A bounded set of verified findings, source references, conflicts and unresolved questions, with an explicit statement of coverage.

**Verified resolution**: An independently correct, on-time completion of the assigned work that requires no redo.

**Verified contribution**: An independently checked intermediate result that demonstrably reduces the remaining work of the parent. A subtask resolution may be a contribution at the parent level, but earns no second credit.

**Semantic coverage**: The portion of the authorized question established by evidence. Only a contract permitting partial coverage can accept a complete answer with unresolved parts.

**Recovered frontier capacity**: The reduction in frontier-model consumption compared with a named matched workflow after including routing, review, retrieval and redo. Incremental recovery compares against the same preparation and rules without local inference.

**Local work ceiling**: The share of answer-required arrivals that the frozen rules leave unresolved. Verified local work cannot exceed it, because a rule resolution earns no model credit.
