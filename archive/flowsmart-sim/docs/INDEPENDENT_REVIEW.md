# Independent review

**Status: PENDING.** No independent reviewer has signed off yet. Update this file only with a real reviewer's name, affiliation, date and comments, and link their signed note.

## What we ask a reviewer to check
- [ ] `./reproduce.sh` runs and reproduces `results/summary.md` within random-seed noise
- [ ] Baselines are fair: the optimised fixed plans were searched on the same dev seeds and objective as FlowSmart, and the grids are wide enough (results/tune_fixed_*.json)
- [ ] Controller parameters were tuned only on seeds 101-110, not on the reported test seeds
- [ ] Safe clearance (3 s amber + 2 s all-red) is applied on every change
- [ ] Throughput is preserved: equal trips completed, no teleports, no entry backlog
- [ ] The HBEFA4 vehicle-class mapping is reasonable for Indian BS-IV fleets
- [ ] Statistics (SD, 95% CI, paired tests) are computed correctly
- [ ] Stated limitations are adequate

## Suggested reviewers
A faculty member or PhD researcher in transportation engineering or traffic simulation, for example at an IIT civil-engineering transportation group, CSIR-CRRI or CEPT University (Ahmedabad).

## Request email template
> Subject: Request: 30-minute review of an open traffic-signal simulation (Earth Prize student project)
>
> Dear Dr ___,
> We are two students from Ahmedabad building FlowSmart, a low-cost adaptive signal that cuts idling and clears ambulances. We have published an open SUMO study (link) with 30 test seeds, paired statistics and robustness tests. Would you be willing to spend about 30 minutes checking the method against the attached checklist, and send a short note with any concerns? We will credit you in our Earth Prize submission only with your permission.
> Thank you, Aarav Jalan and Darsh Zaveri
