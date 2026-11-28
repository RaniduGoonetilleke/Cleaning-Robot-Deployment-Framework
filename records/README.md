# Records

The capability and clarification records listed below are frozen inputs to the
paper's planning calculations. They keep their exact bytes so the recorded
decisions can be reproduced. Some UR5 entries
keep wording written before we reviewed our training archive and controller
programs (quoted below):

| File | Entry | Earlier wording | Row in the record update |
| --- | --- | --- | --- |
| `CASE_CAPABILITY_RECORDS.json` | UR5-03 | 511 images, 70 % training / 30 % validation, 50 epochs; no held-out test set | "No held-out test; no logs" and "511 images, 70/30 split and 99.5% belong to one identified run" |
| `CASE_CAPABILITY_RECORDS.json` | UR5-08 | the robot adjusted its approach to the detected position | "Detection adjusts the wiping waypoints" |
| `CASE_CAPABILITY_RECORDS.json` | UR5-13 | the cycle stops when the detector classifies the region as clean | "The wiping loop stops when the region is clean" |
| `UR5_OPERATION_CLARIFICATION.json` | C4 | stops when the region is classified as clean | "The wiping loop stops when the region is clean" |
| `UR5_OPERATION_CLARIFICATION.json` | C5 | the robot adjusted its approach to the detected position | "Detection adjusts the wiping waypoints" |

Read these entries with [the record update](../docs/UR5_RECORD_UPDATES.md), which
gives our revised interpretation. `UR5_OPERATION_CONFIRMATION_R37.json` is our
corrected operating summary. The UR5 profiles in the three catalogues carry the
same earlier qualifiers. A missing result in these records does not prove that a
test or measurement never occurred.
