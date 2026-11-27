# Robot QA: Smart Sorting Validator
# Educational project for Stanford Code in Place.
# All data is fictional. This program does not control or certify real robots.


# === CONSTANTS ===

TARGET_WEIGHT_G = 200   # expected box weight, grams
TOLERANCE_G = 10        # allowed deviation, grams (inclusive)

ACCEPT = "ACCEPT"       # weight within tolerance
REJECT = "REJECT"       # weight outside tolerance
HOLD = "HOLD"           # no valid measurement -> no normal sorting decision

# Check statuses and verdicts
PASS = "PASS"
FAIL = "FAIL"
NOT_EVALUATED = "NOT_EVALUATED"
UNVERIFIED = "UNVERIFIED"

# Failure codes
MISSING_RESULT = "MISSING_RESULT"
GRIP_FAILURE = "GRIP_FAILURE"
WEIGHING_SKIPPED = "WEIGHING_SKIPPED"
INVALID_WEIGHT = "INVALID_WEIGHT"
WRONG_DESTINATION = "WRONG_DESTINATION"

# Recorded-outcome keys that must be present for a task to be evaluated
REQUIRED_KEYS = ["grip_success", "weighed", "actual_destination"]


# === VALIDATION FUNCTIONS ===

def is_valid_weight(value):
    """Return True if value is a usable measured weight: an int or float above 0.

    type() is used on purpose: type(True) is bool, not int,
    so True/False are rejected even though Python treats them as 1/0.
    """
    if type(value) != int and type(value) != float:
        return False
    return value > 0


def is_within_tolerance(weight_g):
    """Return True if weight_g is within TARGET_WEIGHT_G +/- TOLERANCE_G (boundaries included).

    Expects a valid weight; call is_valid_weight() first.
    """
    return abs(weight_g - TARGET_WEIGHT_G) <= TOLERANCE_G


def get_expected_destination(measured_weight_g):
    """Return the bin the box SHOULD go to, based only on the measured weight.

    This is the rule oracle: it never looks at where the robot actually put the box.
    """
    if not is_valid_weight(measured_weight_g):
        return HOLD
    if is_within_tolerance(measured_weight_g):
        return ACCEPT
    return REJECT


def make_check(name, status, detail):
    """Build one check entry for a result."""
    return {"name": name, "status": status, "detail": detail}


def add_not_evaluated(checks, names, reason):
    """Append a NOT_EVALUATED entry for each check name."""
    for name in names:
        checks.append(make_check(name, NOT_EVALUATED, reason))


def decide_verdict(codes, checks):
    """UNVERIFIED if the record is incomplete, FAIL if any check failed, else PASS."""
    if MISSING_RESULT in codes:
        return UNVERIFIED
    for check in checks:
        if check["status"] == FAIL:
            return FAIL
    return PASS


def build_result(task, codes, expected, actual, checks):
    """Package everything about one validated task into a dictionary."""
    return {
        "case_id": task.get("case_id", "UNKNOWN"),
        "verdict": decide_verdict(codes, checks),
        "codes": codes,
        "expected": expected,
        "actual": actual,
        "checks": checks,
    }


def validate_task(task):
    """Validate one recorded task. Checks run in a fixed order; a failed
    prerequisite stops the checks that depend on it."""
    checks = []
    codes = []
    expected = None                          # stays None if never determined
    actual = task.get("actual_destination")  # None if absent or not placed

    # 1. Record complete
    missing_keys = []
    for key in REQUIRED_KEYS:
        if key not in task:
            missing_keys.append(key)
    if len(missing_keys) > 0:
        codes.append(MISSING_RESULT)
        checks.append(make_check("Record complete", FAIL,
                                 "missing key(s): " + ", ".join(missing_keys)))
        add_not_evaluated(checks, ["Grip", "Weighing", "Weight valid", "Destination"],
                          "record incomplete")
        return build_result(task, codes, expected, actual, checks)
    checks.append(make_check("Record complete", PASS, "all required keys present"))

    # 2. Grip
    if task["grip_success"] is not True:
        codes.append(GRIP_FAILURE)
        checks.append(make_check("Grip", FAIL,
                                 "grip_success = " + str(task["grip_success"])))
        add_not_evaluated(checks, ["Weighing", "Weight valid", "Destination"],
                          "box was not picked up")
        return build_result(task, codes, expected, actual, checks)
    checks.append(make_check("Grip", PASS, "box picked up"))

    # 3. Weighing performed, 4. Weight valid
    if task["weighed"] is True:
        checks.append(make_check("Weighing", PASS, "weighing completed"))
        measured = task.get("measured_weight_g")
        if is_valid_weight(measured):
            checks.append(make_check("Weight valid", PASS, str(measured) + " g"))
        else:
            codes.append(INVALID_WEIGHT)
            checks.append(make_check("Weight valid", FAIL,
                                     "measured_weight_g = " + str(measured) + " -> expected HOLD"))
        expected = get_expected_destination(measured)   # returns HOLD if invalid
    else:
        codes.append(WEIGHING_SKIPPED)
        checks.append(make_check("Weighing", FAIL,
                                 "weighed = " + str(task["weighed"]) + " -> expected HOLD"))
        add_not_evaluated(checks, ["Weight valid"], "weighing was skipped")
        expected = HOLD

    # 5. Destination (always checked once the box was picked up)
    if actual == expected:
        checks.append(make_check("Destination", PASS,
                                 "expected " + str(expected) + ", actual " + str(actual)))
    else:
        codes.append(WRONG_DESTINATION)
        checks.append(make_check("Destination", FAIL,
                                 "expected " + str(expected) + ", actual " + str(actual)))

    return build_result(task, codes, expected, actual, checks)


# === SAMPLE DATA ===
# FICTIONAL test cases, inspired by common pick-and-place sorting scenarios.
# Not collected from any real robot. Expected outcomes are NOT stored here:
# they are written by hand in the self-tests, so the validator cannot grade itself.

SAMPLE_CASES = [
    {
        "case_id": "TC-01",
        "description": "Accepted box sorted correctly",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 200,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-02",
        "description": "Heavy box rejected correctly",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 235,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 235,
        "actual_destination": REJECT,
    },
    {
        "case_id": "TC-03",
        "description": "Light box rejected correctly",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 160,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 160,
        "actual_destination": REJECT,
    },
    {
        "case_id": "TC-04",
        "description": "Color pair: white box, same weight as TC-01",
        "color": "white",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 200,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-05",
        "description": "Orientation pair: box on its side, same weight as TC-01",
        "color": "brown",
        "orientation": "on_side",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 200,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-06",
        "description": "Lower boundary: 190 g accepted",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 190,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 190,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-07",
        "description": "Upper boundary: 210 g accepted",
        "color": "brown",
        "orientation": "rotated",
        "nominal_weight_g": 210,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 210,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-08",
        "description": "Just outside boundary: 211 g rejected",
        "color": "white",
        "orientation": "upright",
        "nominal_weight_g": 211,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 211,
        "actual_destination": REJECT,
    },
    {
        "case_id": "TC-09",
        "description": "In-tolerance box sent to the wrong bin",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 198,
        "actual_destination": REJECT,
    },
    {
        "case_id": "TC-10",
        "description": "Boundary defect: 189 g box accepted",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 189,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 189,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-11",
        "description": "Gripper failed to pick up the box",
        "color": "white",
        "orientation": "on_side",
        "nominal_weight_g": 200,
        "grip_success": False,
        "weighed": False,
        "measured_weight_g": None,
        "actual_destination": None,
    },
    {
        "case_id": "TC-12",
        "description": "Lucky guess: weighing skipped, box sorted anyway",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": False,
        "measured_weight_g": None,
        "actual_destination": ACCEPT,
    },
    {
        "case_id": "TC-13",
        "description": "Weighed but no measured weight, box held safely",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": None,
        "actual_destination": HOLD,
    },
    {
        "case_id": "TC-14",
        "description": "Execution result missing from the record",
        "color": "brown",
        "orientation": "upright",
        "nominal_weight_g": 200,
        "grip_success": True,
        "weighed": True,
        "measured_weight_g": 200,
        # "actual_destination" intentionally absent
    },
]

# Test suites, as lists of case IDs
NOMINAL_BATCH = ["TC-01", "TC-02", "TC-03", "TC-04", "TC-05", "TC-06", "TC-07", "TC-08"]

FULL_REGRESSION = ["TC-01", "TC-02", "TC-03", "TC-04", "TC-05", "TC-06", "TC-07",
                   "TC-08", "TC-09", "TC-10", "TC-11", "TC-12", "TC-13", "TC-14"]


# === SUMMARY ===

def summarize(results):
    """Count verdicts and failure codes across a list of results from validate_task()."""
    total = len(results)
    passed = 0
    failed = 0
    unverified = 0
    code_counts = {}
    failed_ids = []

    for result in results:
        if result["verdict"] == PASS:
            passed += 1
        elif result["verdict"] == FAIL:
            failed += 1
            failed_ids.append(result["case_id"])
        elif result["verdict"] == UNVERIFIED:
            unverified += 1

        for code in result["codes"]:
            if code in code_counts:
                code_counts[code] += 1
            else:
                code_counts[code] = 1

    if total == 0:
        pass_rate = 0
    else:
        pass_rate = round(passed / total * 100, 1)   # UNVERIFIED stays in the denominator

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "unverified": unverified,
        "pass_rate": pass_rate,
        "code_counts": code_counts,
        "failed_ids": failed_ids,
    }


def get_release_status(summary):
    """No cases -> UNVERIFIED; any FAIL -> NOT READY; else any UNVERIFIED -> UNVERIFIED; else READY."""
    if summary["total"] == 0:
        return "UNVERIFIED"
    if summary["failed"] > 0:
        return "NOT READY"
    if summary["unverified"] > 0:
        return "UNVERIFIED"
    return "READY"


# === SELF TESTS ===

def test_weight_rules():
    # is_valid_weight
    assert is_valid_weight(190), "190 is a valid weight"
    assert not is_valid_weight(None), "None is not a weight"
    assert not is_valid_weight(True), "True must not count as 1 g"
    assert not is_valid_weight(-5), "Negative weight is invalid"

    # is_within_tolerance: boundaries are inclusive
    assert not is_within_tolerance(189), "189 is outside tolerance"
    assert is_within_tolerance(190), "190 is the lower boundary (inclusive)"
    assert is_within_tolerance(210), "210 is the upper boundary (inclusive)"
    assert not is_within_tolerance(211), "211 is outside tolerance"

    # get_expected_destination
    assert get_expected_destination(189) == REJECT, "189 g -> REJECT"
    assert get_expected_destination(190) == ACCEPT, "190 g -> ACCEPT"
    assert get_expected_destination(210) == ACCEPT, "210 g -> ACCEPT"
    assert get_expected_destination(211) == REJECT, "211 g -> REJECT"
    assert get_expected_destination(None) == HOLD, "None -> HOLD"
    assert get_expected_destination(True) == HOLD, "True -> HOLD"
    assert get_expected_destination(-5) == HOLD, "-5 g -> HOLD"

    print("Step 1 self-tests passed: weight rules and expected destination.")


def find_case(case_id):
    """Return the sample case with this ID, or None."""
    for task in SAMPLE_CASES:
        if task["case_id"] == case_id:
            return task
    return None


def get_check_status(result, check_name):
    """Return the status of one named check in a result, or None."""
    for check in result["checks"]:
        if check["name"] == check_name:
            return check["status"]
    return None


def test_validate_task():
    # Every result reports all 5 checks, in the same order
    for task in SAMPLE_CASES:
        result = validate_task(task)
        assert len(result["checks"]) == 5, task["case_id"] + ": expected 5 checks"

    # TC-01: correct accept
    r = validate_task(find_case("TC-01"))
    assert r["verdict"] == PASS, "TC-01 verdict"
    assert r["codes"] == [], "TC-01 codes"
    assert r["expected"] == ACCEPT, "TC-01 expected destination"

    # TC-09: 198 g belongs in ACCEPT, robot chose REJECT
    r = validate_task(find_case("TC-09"))
    assert r["verdict"] == FAIL, "TC-09 verdict"
    assert r["codes"] == [WRONG_DESTINATION], "TC-09 codes"
    assert r["expected"] == ACCEPT, "TC-09 expected destination"

    # TC-11: grip failure stops all dependent checks
    r = validate_task(find_case("TC-11"))
    assert r["verdict"] == FAIL, "TC-11 verdict"
    assert r["codes"] == [GRIP_FAILURE], "TC-11 codes"
    assert get_check_status(r, "Grip") == FAIL, "TC-11 grip check"
    assert get_check_status(r, "Weighing") == NOT_EVALUATED, "TC-11 weighing not evaluated"
    assert get_check_status(r, "Weight valid") == NOT_EVALUATED, "TC-11 weight not evaluated"
    assert get_check_status(r, "Destination") == NOT_EVALUATED, "TC-11 destination not evaluated"

    # TC-12: lucky guess, ACCEPT without a measurement is wrong
    r = validate_task(find_case("TC-12"))
    assert r["verdict"] == FAIL, "TC-12 verdict"
    assert r["codes"] == [WEIGHING_SKIPPED, WRONG_DESTINATION], "TC-12 codes"
    assert r["expected"] == HOLD, "TC-12 expected destination"
    assert get_check_status(r, "Weight valid") == NOT_EVALUATED, "TC-12 weight not evaluated"
    assert get_check_status(r, "Destination") == FAIL, "TC-12 destination still checked"

    # TC-14: missing result is UNVERIFIED, not FAIL
    r = validate_task(find_case("TC-14"))
    assert r["verdict"] == UNVERIFIED, "TC-14 verdict"
    assert r["codes"] == [MISSING_RESULT], "TC-14 codes"
    assert r["expected"] is None, "TC-14 expected not determined"
    assert get_check_status(r, "Grip") == NOT_EVALUATED, "TC-14 grip not evaluated"

    print("Step 2 self-tests passed: validate_task() on TC-01, 09, 11, 12, 14.")


def validate_cases(case_ids):
    """Validate the listed sample cases and return their results."""
    results = []
    for case_id in case_ids:
        results.append(validate_task(find_case(case_id)))
    return results


def test_summary():
    # Original Step 4 5-case summary
    s = summarize(validate_cases(["TC-01", "TC-09", "TC-11", "TC-12", "TC-14"]))
    assert s["total"] == 5, "total"
    assert s["passed"] == 1, "passed"
    assert s["failed"] == 3, "failed"
    assert s["unverified"] == 1, "unverified"
    assert s["pass_rate"] == 20.0, "pass rate"
    assert s["failed_ids"] == ["TC-09", "TC-11", "TC-12"], "failed IDs"
    assert s["code_counts"] == {WRONG_DESTINATION: 2, GRIP_FAILURE: 1,
                                WEIGHING_SKIPPED: 1, MISSING_RESULT: 1}, "code counts"
    assert get_release_status(s) == "NOT READY", "5-case release status"

    # Empty input does not divide by zero
    assert summarize([])["pass_rate"] == 0, "empty pass rate"
    assert get_release_status(summarize([])) == "UNVERIFIED", "no executed cases -> UNVERIFIED, not READY"

    # All three release statuses
    s = summarize(validate_cases(["TC-01"]))
    assert get_release_status(s) == "READY", "only PASS -> READY"

    s = summarize(validate_cases(["TC-01", "TC-14"]))
    assert get_release_status(s) == "UNVERIFIED", "no FAIL + UNVERIFIED -> UNVERIFIED"

    s = summarize(validate_cases(["TC-01", "TC-14", "TC-09"]))
    assert get_release_status(s) == "NOT READY", "FAIL beats UNVERIFIED -> NOT READY"

    print("Step 4 self-tests passed: summarize() and all 3 release statuses.")


def test_full_suite():
    # Every suite ID points to a real case
    for case_id in FULL_REGRESSION:
        assert find_case(case_id) is not None, case_id + " missing from SAMPLE_CASES"
    assert len(SAMPLE_CASES) == 14, "14 sample cases"

    # New positive and boundary cases: verdict / expected destination
    passing = [
        ["TC-02", REJECT],
        ["TC-03", REJECT],
        ["TC-04", ACCEPT],
        ["TC-05", ACCEPT],
        ["TC-06", ACCEPT],
        ["TC-07", ACCEPT],
        ["TC-08", REJECT],
    ]
    for pair in passing:
        case_id = pair[0]
        r = validate_task(find_case(case_id))
        assert r["verdict"] == PASS, case_id + " verdict"
        assert r["codes"] == [], case_id + " codes"
        assert r["expected"] == pair[1], case_id + " expected destination"

    # TC-10: 189 g accepted, should have been rejected
    r = validate_task(find_case("TC-10"))
    assert r["verdict"] == FAIL, "TC-10 verdict"
    assert r["codes"] == [WRONG_DESTINATION], "TC-10 codes"
    assert r["expected"] == REJECT, "TC-10 expected destination"

    # TC-13: no measured weight, but the box was held safely
    r = validate_task(find_case("TC-13"))
    assert r["verdict"] == FAIL, "TC-13 verdict"
    assert r["codes"] == [INVALID_WEIGHT], "TC-13 codes"
    assert r["expected"] == HOLD, "TC-13 expected destination"
    assert get_check_status(r, "Weight valid") == FAIL, "TC-13 weight check"
    assert get_check_status(r, "Destination") == PASS, "TC-13 destination handled safely"

    # Nominal batch
    s = summarize(validate_cases(NOMINAL_BATCH))
    assert s["total"] == 8, "nominal total"
    assert s["passed"] == 8, "nominal passed"
    assert s["failed"] == 0, "nominal failed"
    assert s["unverified"] == 0, "nominal unverified"
    assert s["pass_rate"] == 100.0, "nominal pass rate"
    assert s["code_counts"] == {}, "nominal code counts"
    assert get_release_status(s) == "READY", "nominal release status"

    # Full regression
    s = summarize(validate_cases(FULL_REGRESSION))
    assert s["total"] == 14, "full total"
    assert s["passed"] == 8, "full passed"
    assert s["failed"] == 5, "full failed"
    assert s["unverified"] == 1, "full unverified"
    assert s["pass_rate"] == 57.1, "full pass rate"
    assert s["failed_ids"] == ["TC-09", "TC-10", "TC-11", "TC-12", "TC-13"], "full failed IDs"
    # WRONG_DESTINATION: TC-09, TC-10, TC-12 (secondary)
    assert s["code_counts"] == {WRONG_DESTINATION: 3, GRIP_FAILURE: 1, WEIGHING_SKIPPED: 1,
                                INVALID_WEIGHT: 1, MISSING_RESULT: 1}, "full code counts"
    assert get_release_status(s) == "NOT READY", "full release status"

    print("Step 5 self-tests passed: 14 cases, NOMINAL_BATCH and FULL_REGRESSION.")


# === UI / MAIN ===

CHECK_NAME_WIDTH = 18   # dot leaders line up the check details


def status_label(status):
    """Turn a check status into a short console label."""
    if status == PASS:
        return "[PASS]"
    if status == FAIL:
        return "[FAIL]"
    if status == NOT_EVALUATED:
        return "[ -- ]"
    return "[ ?? ]"


def print_result(task, result):
    """Print one validated task. Display only: no validation happens here."""
    print("[" + result["case_id"] + "] " + result["verdict"] + "  " + task.get("description", ""))
    print("  " + str(task.get("color")) + " | " + str(task.get("orientation"))
          + " | nominal " + str(task.get("nominal_weight_g")) + " g")
    print()

    for check in result["checks"]:
        name = check["name"]
        dots = "." * (CHECK_NAME_WIDTH - len(name))
        print("  " + status_label(check["status"]) + " " + name + " " + dots + " " + check["detail"])
    print()

    print("  Expected: " + str(result["expected"]) + "  |  Actual: " + str(result["actual"]))
    if len(result["codes"]) > 0:
        codes_text = ", ".join(result["codes"])
    else:
        codes_text = "none"
    print("  Codes: " + codes_text)


def print_summary(summary):
    """Print the QA summary and release status. Display only."""
    print("--- Summary ---")
    print("Total: " + str(summary["total"]))
    print("Passed: " + str(summary["passed"]))
    print("Failed: " + str(summary["failed"]))
    print("Unverified: " + str(summary["unverified"]))
    print("Pass rate: " + str(summary["pass_rate"]) + "%")
    print()

    print("Failure codes:")
    if len(summary["code_counts"]) == 0:
        print("  none")
    for code in summary["code_counts"]:
        print("  " + code + ": " + str(summary["code_counts"][code]))
    print()

    if len(summary["failed_ids"]) > 0:
        print("Failed cases: " + ", ".join(summary["failed_ids"]))
    else:
        print("Failed cases: none")
    print("Release status: " + get_release_status(summary))
    print("Educational simulation only — this status is not a real robot safety certification.")


def run_suite(title, case_ids):
    """Validate a suite, print every case result, then the summary."""
    print()
    print("=== " + title + " ===")
    results = []
    for case_id in case_ids:
        task = find_case(case_id)
        result = validate_task(task)
        results.append(result)
        print()
        print_result(task, result)
    print()
    print_summary(summarize(results))


def run_self_checks():
    """Run every self-test. A failing assert stops the program with its message."""
    print()
    test_weight_rules()
    test_validate_task()
    test_summary()
    test_full_suite()
    print("All self-checks passed.")


def print_menu():
    print()
    print("Robot QA — Smart Sorting Validator")
    print()
    print("1. Run nominal batch")
    print("2. Run full regression")
    print("3. Run self-checks")
    print("0. Exit")


def main():
    running = True
    while running:
        print_menu()
        choice = input("Choose an option: ").strip()
        if choice == "1":
            run_suite("NOMINAL BATCH", NOMINAL_BATCH)
        elif choice == "2":
            run_suite("FULL REGRESSION", FULL_REGRESSION)
        elif choice == "3":
            run_self_checks()
        elif choice == "0":
            print("Goodbye.")
            running = False
        else:
            print("Please choose 0, 1, 2, or 3.")


if __name__ == "__main__":
    main()
