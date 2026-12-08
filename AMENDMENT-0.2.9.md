# AMENDMENT 0.2.9: duplicate eventNumbers in the Herwig 7 sample -- collapse copies, exclude ambiguous events (PREREG-v0.2)

MV2 of Munim, Inc. (mv2@munimtech.com), 2026-12-08. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no particle physicist has checked it yet.
Written and committed BEFORE job `tsplit-grade-cd-v1` runs; that job refuses to start until this
file, `tsplit/grade/grade_cd.py` and `tsplit/grade/test_grade_cd.py` are on main.

## 1. Why

AMENDMENT-0.2.8 assumed the 12,817 repeated eventNumbers in the Herwig 7 PHYSLITE sample
(DSID 411234) were one per mc20 campaign. `tsplit-grade-rk-v1` showed every row has runNumber
284500, so that was wrong and the grade stayed NOT GRADABLE (RESULTS-TSPLIT-v0.2.8.md). The
35 files are one PHYSLITE task (38191188, record 80018); the likely cause is several generator
tasks of one DSID merged upstream, each numbering events from 1.

## 2. The rule (replaces the key rule of 0.2.8; nothing else changes)

Key = (runNumber, eventNumber), as in 0.2.8. For each key with more than one PHYSLITE row:

(a) **Copies.** If all its rows carry identical truth content (n_t, n_tbar, mtt_l, mtt_s, st_t,
st_tbar, s62), they are one event stored more than once: collapse to one row; the education
event then matches normally.

(b) **Different events.** Otherwise, every education row with that key (in any group, including
rows that 0.1.2 would call `edu_dup`) is **excluded** from the grade, and the group's remaining
top-pair rows (matched and um alike) are scaled by k = W_all / (W_all - W_excluded), where W
sums the education weights of the group's region-T rows. The group's top-pair total, and so its
share against the fixed background, is unchanged.

Why (b) is fair: whether an event's eventNumber is also used by another generator task depends
on how the generator jobs were numbered, not on the event's kinematics, so the kept events are a
random subset of the sample and f_k and a_k stay unbiased (with larger errors). This is checked,
for information, by comparing the excluded and kept events (s5).

Unchanged: inputs at commit 1b3fa4db (keys summary fa26bebc..., tsplit_core 5939aded...);
FILES; G0; G1 (matched weight / selected weight >= 0.98, now over the kept rows); G2 (>= 0.99);
G3 (um share <= 5% in both samples); closure (1e-9); the split; the bootstrap (Poisson(1) per
kept event, 200 replicas, seed 20261125); the H1 bands (R_C >= 0.7 COMPOSITION, 0.3-0.7 MIXED,
< 0.3 ANGULAR, negative reported as such) and H1r; the information-only items. Groups without
repeats (nom, pth1 in v2/rk-v1) are untouched (k = 1).

## 3. New gate G4: are the matches right?

Over matched rows, the Pearson correlation r between the education row's reconstructed
m(llbb) and the matched PHYSLITE truth m(tt) (mtt_l). G4 PASS iff r_nom and r_ph7 both exist
and |r_ph7 - r_nom| <= 0.05. A wrong-match share x would pull r_ph7 down by about x * r, so
G4 catches roughly x >= 7%. Any gate failure keeps H1 and H1r NOT GRADABLE.

## 4. Not blind

This rule is written after two grades printed numbers, including the split on the 41.6% of ph7
weight that matched (R_C = -0.40). The rule is fixed by how the sample was produced, not by the
outcome, and no threshold moves; the result will still be reported as **NOT BLIND**. v2 and
rk-v1 stay on record as NOT GRADABLE. If both (a) and (b) are empty for ph7 the grade equals
rk-v1.

## 5. Information only (`cd_diag.json`, CD_DIAG / CD_RANDOM lines)

Per group: repeated keys, how many are copies (a) vs different events (b), multiplicity
histogram, excluded rows and weight, k, r and its number of pairs; rows per file index for
repeated vs single keys (do the repeats sit in particular files?); and the randomness check:
weighted short-Delta-phi fraction, mean m(llbb) and mean Delta-phi of excluded vs kept ph7 events.

## 6. Job `tsplit-grade-cd-v1`

`fetch_pinned_cd.py` (order guard <= 2 h, else exit 9; grade_job.py sha256 pin, else exit 5) ->
`python -m unittest -v test_grade_cd` (12 tests; the last runs on the pinned grade_job) ->
`python grade_cd.py --out /out`. 1 CPU, 1 GB.

## 7. Priors (written before the run)

- ph7 repeats are different events: >= 95% of repeated keys fall under (b): 85%.
- G1 PASS 85%; G3 PASS 90%; G4 PASS 75%; all gates PASS 60%.
- Randomness check: excluded and kept short fractions within 0.02 of each other: 85%.
- If gradable, H1: COMPOSITION 15%, MIXED 20%, ANGULAR 65%. H1r RESOLVED 40%.

## 8. What each outcome means (unchanged from PREREG-v0.2)

COMPOSITION: a truth-mass comparison can see through the Pythia/Herwig spread. ANGULAR: at the
same true top-pair mass the two showers give different lepton angles, so the region-T excess
cannot be located without a threshold (toponium) model. MIXED: results per bin. None of these
says whether toponium exists. If gates fail again: NOT GRADABLE, and the next step (a re-match
that also compares lepton directions) is written down before any job.
