---- MODULE SmokeExample ----
EXTENDS Naturals

CONSTANTS
    Models,
    AllowSelfAudit

VARIABLES
    builder,
    auditor,
    merged

vars == <<builder, auditor, merged>>

TypeOK ==
    /\ builder \in Models
    /\ auditor \in Models
    /\ merged \in BOOLEAN

Init ==
    /\ builder \in Models
    /\ auditor \in Models
    /\ merged = FALSE
    /\ (AllowSelfAudit \/ auditor /= builder)

Merge ==
    /\ ~merged
    /\ (AllowSelfAudit \/ auditor /= builder)
    /\ merged' = TRUE
    /\ UNCHANGED <<builder, auditor>>

Next ==
    \/ Merge
    \/ UNCHANGED vars

NoSelfAuditMerge ==
    merged => (auditor /= builder)

Spec == Init /\ [][Next]_vars

====
