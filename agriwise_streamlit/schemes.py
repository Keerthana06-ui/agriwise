import json
from pathlib import Path

ACRES_TO_HECTARES = 0.404686
SCHEMES_JSON_PATH = Path(__file__).resolve().parent / "schemes.json"


def load_schemes_data():
    with open(SCHEMES_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("schemes", []), data.get("last_verified", "Unknown")


def acres_to_hectares(acres: float) -> float:
    return round(float(acres) * ACRES_TO_HECTARES, 2)


def _evaluate_scheme(scheme: dict, profile: dict):
    sid = scheme.get("id")
    age = profile.get("age", 35)
    land_acres = float(profile.get("land_size_acres", 0.0))
    land_ha = acres_to_hectares(land_acres)
    is_landowner = bool(profile.get("is_landowner", False))
    wants_irrigation = bool(profile.get("wants_irrigation", False))
    is_taxpayer = bool(profile.get("is_taxpayer", False))
    is_govt_emp = bool(profile.get("is_govt_emp", False))
    has_other_pension = bool(profile.get("has_other_pension", False))
    has_ekyc = bool(profile.get("has_ekyc", False))
    has_notified_crop = bool(profile.get("has_notified_crop", True))

    reasons = []
    status = "Eligible"

    if sid == "pm_kisan":
        reasons.append(f"{'PASS' if is_landowner else 'FAIL'}: Cultivable land in your name")
        reasons.append(f"{'PASS' if not is_taxpayer else 'FAIL'}: No family member paid income tax last year")
        reasons.append(f"{'PASS' if not is_govt_emp else 'FAIL'}: Not a serving/retired govt employee or pensioner ≥ ₹10,000/mo")
        if not (is_landowner and not is_taxpayer and not is_govt_emp):
            status = "Not Eligible"
        elif not has_ekyc:
            status = "Needs Verification"
            reasons.append("CHECK: Complete Aadhaar eKYC & bank seeding before applying")
        else:
            reasons.append("PASS: eKYC / Aadhaar seeding marked ready")

    elif sid == "pmfby":
        reasons.append("PASS: Open to both landowners and tenant/sharecropper farmers")
        if not has_notified_crop:
            status = "Needs Verification"
            reasons.append("CHECK: Confirm your crop & district are notified for the current season")
        else:
            reasons.append("PASS: Notified crop/area confirmation checked")
        if not is_landowner:
            status = "Needs Verification"
            reasons.append("CHECK: Valid tenancy agreement / sowing certificate required")

    elif sid == "pm_kmdy":
        age_ok = 18 <= age <= 40
        land_ok = land_ha <= 2.0
        reasons.append(f"{'PASS' if age_ok else 'FAIL'}: Age 18–40 years (entered: {age})")
        reasons.append(f"{'PASS' if land_ok else 'FAIL'}: Land ≤ 2.00 ha (entered: {land_ha:.2f} ha / {land_acres} acres)")
        reasons.append(f"{'PASS' if not is_taxpayer else 'FAIL'}: Not an income-tax payer")
        reasons.append(f"{'PASS' if not has_other_pension else 'FAIL'}: Not already enrolled in NPS/ESIC/EPFO")
        if not (age_ok and land_ok and not is_taxpayer and not has_other_pension):
            status = "Not Eligible"

    elif sid == "kcc":
        reasons.append("PASS: Open to landowners, tenant farmers, oral lessees, and sharecroppers")
        if not has_ekyc:
            status = "Needs Verification"
            reasons.append("CHECK: Confirm Aadhaar-linked KYC and bank account status")
        else:
            reasons.append("PASS: KYC / Aadhaar seeding marked ready")

    elif sid == "shc":
        reasons.append("PASS: Open to all farmers owning or cultivating agricultural land")
        reasons.append("CHECK: Coordinate sample collection with local Agriculture Office / KVK")

    elif sid == "pmksy":
        if is_landowner and wants_irrigation:
            status = "Eligible"
            reasons.append("PASS: Landowner interested in drip/sprinkler irrigation")
        elif (not is_landowner) and wants_irrigation:
            status = "Needs Verification"
            reasons.append("CHECK: Tenant/lessee micro-irrigation subsidy depends on state norms")
        else:
            status = "Not Eligible"
            reasons.append("FAIL: Micro-irrigation interest not selected")

    return status, reasons


def get_eligible_schemes(profile: dict):
    schemes, _ = load_schemes_data()
    eligible, needs_verification, not_eligible = [], [], []
    for s in schemes:
        status, reasons = _evaluate_scheme(s, profile)
        item = dict(s)
        item["status"] = status
        item["reasons"] = reasons
        if status == "Eligible":
            eligible.append(item)
        elif status == "Needs Verification":
            needs_verification.append(item)
        else:
            not_eligible.append(item)
    return eligible, needs_verification, not_eligible
