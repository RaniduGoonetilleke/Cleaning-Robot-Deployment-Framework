# Reading the UR5 records with the revised manuscript

Our revised manuscript describes the UR5 prototype using the project report,
our saved training records and the supplied controller programs. The earlier
capability catalogues remain frozen inputs so readers can reproduce the paper's
recorded decisions. Their descriptive qualifiers are not an updated training
protocol. The following corrections govern our current interpretation.

| Earlier description | Revised interpretation |
| --- | --- |
| The wiping loop stops when the region is clean | With a valid detection and depth reading, a red or green count above 250 triggers a predefined wiping cycle. The arm returns to the camera position and continues monitoring. A clean display does not end the monitoring loop or cancel a queued trigger. |
| No contact-force value was measured | We did not implement active contact-force regulation in our UR5 prototype, and we report no measured contact-force value. This does not establish whether a separate measurement ever existed. |
| No held-out test; no logs | We have no independent test result supporting the detector performance claim. The later archive contains saved training records and 29 test images for one export, with no test evaluation result in our records. The earlier wording must not be read as proof that no test set or log ever existed. |
| 511 images, 70/30 split and 99.5% belong to one identified run | We cannot establish that combination from our saved runs. The revised manuscript's Table 8 reports the two June runs separately, and Supplementary Methods S11 describes the third saved run. |
| Detection adjusts the wiping waypoints | Our wiping program follows predefined joint waypoints. The separate corner-approach program uses geometry captured from one detection, without a wiping sweep or replanning from subsequent detections during that sequence. |
| About 1 cm is a demonstrated general localisation error | Our report includes a displayed depth comparison, but does not establish the sample count or distribution needed for a general localisation-performance claim. |

A missing trigger is not evidence that the board is clean: a missed detection
or unusable depth can also produce no new trigger.

These corrections apply when reading `records/CASE_CAPABILITY_RECORDS.json`,
`records/UR5_OPERATION_CLARIFICATION.json`, the UR5 profiles in the three
catalogues and any saved examples containing their earlier descriptions.
Those files retain the exact inputs used for the recorded calculations.
They do not admit an independent detection score, a new environment or
force-regulated UR5 wiping. The five requests in
`scripts/ur5_detection_request_example.py` demonstrate that restriction.

`records/UR5_OPERATION_CONFIRMATION_R37.json` is a corrected narrative summary.
Its correction block identifies the preceding summary, retained byte for byte
at `historical/UR5_OPERATION_CONFIRMATION_20260929.json`. The latter is a
historical source, not our current controller description. Our private messages,
UR5 controller code, model weights and dataset are not distributed here.

Sources for the revised interpretation are the manuscript's Section 4.2,
Tables 7 and 8, and Supplementary Methods S11. The changes correct how we
describe existing evidence; they do not report a new experiment or change the
selector's decisions.
