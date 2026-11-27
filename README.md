# Robot QA — Smart Sorting Validator

A Python QA validation tool that checks recorded results from a fictional robotic sorting workflow.

The project is inspired by common QA scenarios in robotic manipulation and automated sorting. All data and workflows used here are fictional.

## Problem

A sorting robot picks up boxes that are the same size but differ in color, weight and starting orientation. For each box, the robot is expected to:

1. grip the box
2. weigh it
3. determine the correct destination
4. place it into `ACCEPT`, `REJECT` or `HOLD`

This project does not control a robot. It checks the **recorded result** of each task against the sorting rules and reports whether the task was performed correctly.

## Sorting rules

| Measured weight | Expected destination |
|---|---|
| 190–210 g (inclusive) | `ACCEPT` |
| below 190 g or above 210 g | `REJECT` |
| no valid measurement | `HOLD` |

- Target: **200 g**
- Tolerance: **±10 g**, boundaries included: `abs(weight - 200) <= 10`

The decision is driven by `measured_weight_g`. The box's `nominal_weight_g`, color and orientation are shown in the output but never affect the expected destination.

## Validation flow

Each task goes through five checks, in this order:

| # | Check | Passes when | On failure |
|---|---|---|---|
| 1 | Record complete | `grip_success`, `weighed` and `actual_destination` keys are present | `MISSING_RESULT`; all later checks are `NOT_EVALUATED` |
| 2 | Grip | `grip_success` is `True` | `GRIP_FAILURE`; weighing, weight and destination are `NOT_EVALUATED` |
| 3 | Weighing | `weighed` is `True` | `WEIGHING_SKIPPED`; expected destination becomes `HOLD`; weight check is `NOT_EVALUATED` |
| 4 | Weight valid | measured weight is a number (not a bool) above 0 | `INVALID_WEIGHT`; expected destination becomes `HOLD` |
| 5 | Destination | actual destination equals expected destination | `WRONG_DESTINATION` |

A failed prerequisite can make later checks `NOT_EVALUATED`. The destination is still checked against `HOLD` when weighing was skipped or the weight was invalid, so the validator can see whether the robot handled the box safely.

**Verdict:**

- `UNVERIFIED` if the code is `MISSING_RESULT`
- otherwise `FAIL` if any check failed
- otherwise `PASS`

## Failure codes

| Code | Meaning |
|---|---|
| `MISSING_RESULT` | The record does not contain the outcome needed to evaluate the task. |
| `GRIP_FAILURE` | The gripper did not pick up the box. |
| `WEIGHING_SKIPPED` | The box was picked up but not weighed. |
| `INVALID_WEIGHT` | Weighing was reported, but there is no usable measured weight. |
| `WRONG_DESTINATION` | The box was placed somewhere other than the expected destination. |

## Test coverage

The project contains 14 fictional scenarios:

| ID | Scenario | Expected verdict |
|---|---|---|
| TC-01 | Accepted box sorted correctly | PASS |
| TC-02 | Heavy box (235 g) rejected | PASS |
| TC-03 | Light box (160 g) rejected | PASS |
| TC-04 | Color pair: white box, same weight as TC-01 | PASS |
| TC-05 | Orientation pair: box on its side, same weight as TC-01 | PASS |
| TC-06 | Lower boundary: 190 g accepted | PASS |
| TC-07 | Upper boundary: 210 g accepted | PASS |
| TC-08 | Just outside boundary: 211 g rejected | PASS |
| TC-09 | 198 g box sent to REJECT | FAIL · `WRONG_DESTINATION` |
| TC-10 | Boundary defect: 189 g box accepted | FAIL · `WRONG_DESTINATION` |
| TC-11 | Grip failure | FAIL · `GRIP_FAILURE` |
| TC-12 | Lucky guess: weighing skipped, box sorted to ACCEPT | FAIL · `WEIGHING_SKIPPED`, `WRONG_DESTINATION` |
| TC-13 | Weighed, but no measured weight; box held | FAIL · `INVALID_WEIGHT` |
| TC-14 | Recorded result missing | UNVERIFIED · `MISSING_RESULT` |

**TC-12 "Lucky guess"** is the most instructive case. The box's nominal weight is 200 g, so `ACCEPT` looks correct. But the robot never weighed it. The validator fails the task because the result was a guess, not a sorting decision based on a measurement.

**TC-13** shows the opposite: the measurement is missing, but the robot correctly placed the box in `HOLD`. The task still fails (`INVALID_WEIGHT`), while the destination check itself passes.

## Test suites

### Nominal Batch: TC-01 to TC-08

| Total | Passed | Failed | Unverified | Pass rate | Release status |
|---|---|---|---|---|---|
| 8 | 8 | 0 | 0 | 100.0% | **READY** |

### Full Regression: TC-01 to TC-14

| Total | Passed | Failed | Unverified | Pass rate | Release status |
|---|---|---|---|---|---|
| 14 | 8 | 5 | 1 | 57.1% | **NOT READY** |

Failed cases: TC-09, TC-10, TC-11, TC-12, TC-13

| Failure code | Count |
|---|---|
| `WRONG_DESTINATION` | 3 (TC-09, TC-10, TC-12) |
| `GRIP_FAILURE` | 1 |
| `WEIGHING_SKIPPED` | 1 |
| `INVALID_WEIGHT` | 1 |
| `MISSING_RESULT` | 1 |

**Release status rules**, checked in this order:

1. no executed cases → `UNVERIFIED`
2. any `FAIL` → `NOT READY`
3. otherwise any `UNVERIFIED` → `UNVERIFIED`
4. otherwise → `READY`

The pass rate counts `UNVERIFIED` cases in the total.

## How to run

Requires Python 3. No packages to install.

```bash
python3 main.py
```

```text
1. Run nominal batch
2. Run full regression
3. Run self-checks
0. Exit
```

Options 1 and 2 print each case result, then a summary with the release status. Option 3 runs all self-checks. Any other input shows a hint and the menu again.

## Self-checks

The project uses plain Python `assert` statements instead of an external test framework, so it stays within the Code in Place level and the standard library.

Expected verdicts, codes and summary numbers are written by hand in the self-tests. They are not stored in the sample data and not generated from the validator's own output, so the validator cannot grade itself.

## Project structure

```text
robot-qa-smart-sorting-validator/
├── main.py
├── README.md
└── .gitignore
```

The application intentionally stays in one Python file, split into commented sections (constants, validation, sample data, summary, self-tests, UI), to keep the project easy to follow.

## Concepts used

- functions
- variables and constants
- conditions (`if` / `elif` / `else`)
- loops (`for`, `while`)
- lists
- dictionaries
- strings (concatenation, `join`, repetition)
- user input
- assertions

## Limitations and future ideas

- The validator trusts the recorded measured weight.
- If the scale reports an incorrect measurement and the robot sorts consistently with that wrong measurement, the MVP will not detect the scale error.
- A future version could compare the measured weight with an independent expected or nominal value.
- Custom test-case entry and execution-duration rules are intentionally outside the MVP.

## Stanford Code in Place Showcase

Robot QA — Smart Sorting Validator checks recorded results from a fictional robotic sorting task against fixed rules, comparing expected and actual outcomes for each box. It classifies failures (grip, skipped weighing, invalid weight, wrong bin, missing result), handles boundary and edge cases, and refuses to count a correct-looking guess as a pass. It is built with core Python only — functions, conditions, loops, lists and dictionaries — and checks itself with hand-written assertions.

## Demo

About 1–2 minutes:

1. **Start:** `python3 main.py`. The validator checks recorded results from a fictional, educational sorting workflow; it does not control a robot.
2. **Option 1, Nominal Batch:** 8 of 8 pass. Show the summary and **READY**.
3. **Option 2, Full Regression:** scroll to the summary: 8 passed, 5 failed, 1 unverified, **NOT READY**.
4. **Scroll up to TC-12, Lucky guess:** `ACCEPT` looks right for a 200 g box, but it was never weighed, so the expected destination is `HOLD` and the task fails.
5. **TC-14:** the result is missing, so every later check is `[ -- ]` and the verdict is **UNVERIFIED**, not FAIL.
6. **Option 3, Self-checks:** all pass. Then **0** to exit.

## Disclaimer

This is an educational QA simulation. All test data is fictional. It does not control, test or certify any real robotic system. `READY`, `NOT READY` and `UNVERIFIED` apply only to the simulated test suite in this project and are not a safety certification for real robotic equipment.
