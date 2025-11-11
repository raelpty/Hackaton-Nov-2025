from fastapi import FastAPI, Body
from fastapi.responses import JSONResponse
import datetime
import json
import time
import hashlib
from rapidfuzz import fuzz, process 
from datetime import datetime as dt, date
from typing import Dict, Any, Optional, List
import random
from rapidfuzz import fuzz, process
app = FastAPI(title="Bank Compliance Emulator", version="1.0")

@app.get("/")
def root():
    return {"message": "Bank Compliance Emulator is running."}

@app.post("/check_credit")
def credit_check(applicant: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulates an internal credit verification (Credit Bureau / Reg Z).
    Evaluates score, DTI, recommendation and spending capacity.
    """
    def spending_capacity(declared_income_monthly: float, credit_score: int, annual_interest_rate: float = 24.0, term_months: int = 12):
        """
        Calculates how much credit a customer can afford based on income, score and interest rate.
        Returns the estimated maximum credit amount and an explanatory note.
        """

        base_dti = 0.40  # base allowed debt-to-income ratio

        # Adjust DTI allowance based on credit score
        if credit_score >= 750:
            dti_allowed = base_dti + 0.05
            risk_level = "low"
        elif credit_score >= 650:
            dti_allowed = base_dti
            risk_level = "moderate"
        else:
            dti_allowed = base_dti - 0.10
            risk_level = "high"

        # Maximum monthly payment allowed
        max_monthly_payment = declared_income_monthly * dti_allowed

        # Convert annual rate → monthly rate
        r = (annual_interest_rate / 100) / 12
        if r <= 0:
            r = 0.0001
        n = term_months

        # Inverse loan formula (PMT inverted)
        P = max_monthly_payment * ((1 + r)**n - 1) / (r * (1 + r)**n)

        return {
            "max_credit_amount": round(P, 2),
            "max_monthly_payment": round(max_monthly_payment, 2),
            "risk_level": risk_level,
            "credit_score": credit_score,
            "annual_interest_rate": annual_interest_rate,
            "term_months": term_months,
            "notes": f"Risk level: {risk_level}. Estimated credit capacity is ${round(P,2)} at an annual rate of {annual_interest_rate}% over {term_months} months."
        }
    declared_income_monthly = float(applicant.get("declared_income_monthly", 4000.0))
    txid = hashlib.sha1(f"{applicant}".encode()).hexdigest()[:12]

    # Deterministic seed for reproducibility
    seed = int(hashlib.sha256(applicant.get("id_identification_document", "").encode()).hexdigest()[-8:], 16)
    rng = random.Random(seed)

    # Simulate credit score
    base_score = 650
    utilization_effect = rng.randint(-60, 40)
    delinquencies_effect = rng.choice([-80, -40, 0])
    inquiries_effect = rng.choice([-10, 0])
    credit_score = max(300, min(850, base_score + utilization_effect + delinquencies_effect + inquiries_effect))

    # Simulate DTI ratio and payment history
    dti = round(rng.uniform(18, 55), 2)
    on_time = round(rng.uniform(85, 100), 1)
    delinquencies = 0 if rng.random() > 0.7 else rng.randint(1, 2)

    # Decision rules
    if credit_score < 580 or dti > 50:
        decision = "decline"
        reasons = ["LOW_CREDIT_SCORE" if credit_score < 580 else "HIGH_DTI"]
    elif credit_score < 650 or dti > 40:
        decision = "review"
        reasons = ["MEDIUM_CREDIT_SCORE" if credit_score < 650 else "ELEVATED_DTI"]
    else:
        decision = "approve"
        reasons = []

    # Adverse action notice (if applicable)
    adverse_action = None
    if decision in ("decline", "review"):
        reason_text_map = {
            "LOW_CREDIT_SCORE": "Credit score below the minimum threshold.",
            "MEDIUM_CREDIT_SCORE": "Credit score below the preferred range.",
            "HIGH_DTI": "Debt-to-Income ratio (DTI) too high.",
            "ELEVATED_DTI": "Debt-to-Income ratio (DTI) elevated."
        }
        adverse_action = {
            "notice_type": "adverse_action",
            "reasons": [reason_text_map.get(r, r) for r in reasons],
            "credit_bureau_reference": "SimulatedBureauInc",
            "disclosure": "Decision partially based on simulated credit information."
        }

    # Spending capacity calculation
    capacity = spending_capacity(declared_income_monthly, credit_score)

    # Final response
    response = {
        "transaction_id": txid,
        "status": "complete",
        "applicant_name": f"{applicant.get('name_identification_document','')} {applicant.get('lastname_identification_document','')}".strip(),
        "credit_score": credit_score,
        "dti": dti,
        "on_time_payments_pct": on_time,
        "delinquencies_12m": delinquencies,
        "recommendation": {
            "decision": decision,
            "reason_codes": reasons,
            "explain": capacity["notes"]
        },
        "spending_capacity": capacity,
        "adverse_action_notice": adverse_action,
        "audit": {
            "checked_on": datetime.datetime.utcnow().isoformat() + "Z",
            "executed_by": "agent_001",
            "execution_ip": "10.14.3.22"
        }
    }

    return response




@app.post("/cip")
def cip(applicant: dict = Body(...)):
    id_doc = applicant.get("id_identification_document")
    name_doc = applicant.get("name_identification_document", "").strip().upper()
    lastname_doc = applicant.get("lastname_identification_document", "").strip().upper()
    address_doc = applicant.get("address_identification_document", "").strip().upper()
    consent_name = applicant.get("name_consent_letter", "").strip().upper()
    consent_lastname = applicant.get("lastname_consent_letter", "").strip().upper()
    date_of_birth = applicant.get("date_of_birth")

    age = None
    is_legal_age = None
    if date_of_birth:
        try:
            dob = dt.strptime(date_of_birth, "%Y-%m-%d").date()
            age = (date.today() - dob).days // 365
            is_legal_age = age >= 18
        except Exception:
            age = None
            is_legal_age = False

    name_match = (name_doc == consent_name) and (lastname_doc == consent_lastname)
    address_complete = len(address_doc) > 10
    id_valid = id_doc is not None and len(id_doc) >= 6

    cip_pass = all([name_match, address_complete, id_valid, is_legal_age])
    txid = hashlib.sha1(f"{applicant}".encode()).hexdigest()[:12]
    result = {
        "cip_result": {
            "verified": cip_pass,
            "fields": {
                "id_identification_document": id_doc,
                "name_identification_document": name_doc,
                "lastname_identification_document": lastname_doc,
                "address_identification_document": address_doc,
                "date_of_birth": date_of_birth,
                "age": age,
                "is_legal_age": is_legal_age
            },
            "comparison": {
                "name_match": name_match,
                "address_complete": address_complete,
                "id_valid": id_valid
            },
            "status": "complete" if cip_pass else "review_required",
            "recommendation": {
                "decision": "approve" if cip_pass else "review",
                "reason": None if cip_pass else "Inconsistencies or not valid age"
            },
            "audit": {
                "transaction_id": txid,
                "checked_on": datetime.datetime.utcnow().isoformat() + "Z",
                "executed_by": "agent_001",
                "execution_ip": "10.14.3.22"
            }
        }
    }

    return result

@app.post("/fair")
def fair_lending_check(application_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulates a basic ECOA / Fair Lending compliance control.
    Evaluates whether protected attributes are present and checks the model's decision
    (approve, review, or decline) to detect potential bias.
    """

    protected_fields = [
        "gender", "sex", "marital_status", "race", "ethnicity",
        "age", "national_origin", "religion", "public_assistance"
    ]

    # --- Detect presence of protected attributes ---
    present_protected_fields = []
    for field in protected_fields:
        if field in application_data and application_data[field] not in (None, "", "unknown", "n/a"):
            present_protected_fields.append(field)

    # --- Decision from credit model ---
    decision = application_data.get("decision") or application_data.get("recommendation", {}).get("decision", "")
    bias_flags = []

    # --- Generate potential bias alerts ---
    if decision in ("decline", "review") and present_protected_fields:
        bias_flags = [
            {
                "field": f,
                "impact": random.choice(["low", "moderate"]),
                "message": f"Potential bias detected for field '{f}' in decision '{decision}'."
            }
            for f in present_protected_fields
        ]

    # --- Compliance status determination ---
    if not present_protected_fields and not bias_flags:
        status = "compliant"
        confidence = 1.0
    elif bias_flags:
        status = "needs_review"
        confidence = 0.6
    else:
        status = "compliant_with_protected_fields"
        confidence = 0.85

    # --- Summary output ---
    fair_summary = {
        "status": status,
        "protected_fields_detected": present_protected_fields,
        "bias_flags": bias_flags,
        "confidence": confidence,
        "checked_on": datetime.datetime.utcnow().isoformat() + "Z",
        "audit": {
            "transaction_id": hashlib.sha1(str(application_data).encode()).hexdigest()[:12],
            "source_model": application_data.get("model_id", "CREDIT_SCORE_MODEL_V1"),
            "decision": decision
        }
    }

    # --- Recommendations ---
    recs = []
    if status == "needs_review":
        recs = [
            "Escalate to compliance committee for human review.",
            "Verify that protected attributes were not used in the automated decision.",
            "Recalculate decision excluding sensitive variables."
        ]
    elif status == "compliant_with_protected_fields":
        recs = [
            "Document evidence that protected attributes were excluded.",
            "Save a snapshot of the model used for traceability."
        ]
    else:
        recs = ["No findings."]

    fair_summary["recommendations"] = recs

    return {"fair_lending_check": fair_summary}




@app.post("/ofac")
def verify_aml(applicant: dict = Body(...)):
    MOCK_OFAC_LIST = [
        {"name": "JOHN DOE", "dob": "1970-01-01", "id": "OFAC-0001"},
        {"name": "MARIA RIVERA", "dob": "1980-05-12", "id": "OFAC-0002"},
        {"name": "CARON ELIZABETH SAMPLE", "dob": None, "id": "OFAC-9999"}  # include to test exact
    ]

    MOCK_PEP_LIST = [
        {"name": "ALFREDO PRESIDENT", "role": "Head of State", "id": "PEP-0001"},
        {"name": "MARIA SENATOR", "role": "Senator", "id": "PEP-0002"}
    ]

    MOCK_ADVERSE_KEYWORDS = [
        "fraud", "money laundering", "embezzle", "investigation", "sanctioned", "arrested"
    ]

    # --- Helpers ---
    def make_txid():
        return hashlib.sha1(f"{time.time()}-{random.random()}".encode()).hexdigest()[:12]

    def normalize_name(name: str) -> str:
        if not name:
            return ""
        # uppercase, remove extra spaces and punctuation except spaces
        import re
        s = re.sub(r"[^A-Z0-9\s]", " ", name.upper())
        s = re.sub(r"\s+", " ", s).strip()
        return s

    def fuzzy_watchlist_search(name: str, candidates: List[Dict[str,Any]], threshold_fuzzy=80):
        """
        Return list of matches with fuzzy score >= threshold_fuzzy.
        Also return exact matches (score 100 or exact equality).
        """
        name_norm = normalize_name(name)
        matches = []
        for c in candidates:
            cname = normalize_name(c.get("name",""))
            # use token_set_ratio for robustness
            score = fuzz.token_set_ratio(name_norm, cname)
            match_type = "none"
            if score >= 95:
                match_type = "exact"
            elif score >= threshold_fuzzy:
                match_type = "fuzzy"
            else:
                match_type = "none"
            if match_type != "none":
                matches.append({
                    "list_name": "OFAC" if "OFAC" in c.get("id","") or candidates is MOCK_OFAC_LIST else "WATCH",
                    "matched_name": c.get("name"),
                    "match_score": int(score),
                    "match_type": match_type,
                    "hit_id": c.get("id")
                })
        return matches

    def pep_search(name: str):
        name_norm = normalize_name(name)
        hits = []
        for p in MOCK_PEP_LIST:
            score = fuzz.token_set_ratio(name_norm, normalize_name(p["name"]))
            if score >= 80:
                hits.append({"pep_id": p["id"], "name": p["name"], "role": p["role"], "score": int(score)})
        return hits

    def adverse_media_check(text_fields: List[str]):
        """
        Very small heuristic: if any keyword appears in text fields -> adverse media hit.
        Return severity based on number of keyword hits.
        """
        joined = " ".join([t.upper() for t in text_fields if t])
        hits = []
        for kw in MOCK_ADVERSE_KEYWORDS:
            if kw.upper() in joined:
                hits.append(kw)
        severity = 0
        if hits:
            severity = min(100, 30 * len(hits))  # 1 hit=30, 2 hits=60, etc.
        return {"hits": hits, "severity": severity}

    def device_risk_simulator(ip: str = None, ua: str = None):
       
        risk = 5 + random.randint(0,10)
        return {"device_risk_score": risk, "ip": ip, "user_agent": ua}

    """
    applicant: dict with keys like 'name_identification_document', 'lastname_identification_document',
               'dob' (optional), 'address_identification_document', etc.
    meta: dict with optional 'ip', 'user_agent'
    """
    tx = make_txid()
    meta = {}
    full_name = " ".join([
        applicant.get("name_identification_document","") or "",
        applicant.get("lastname_identification_document","") or ""
    ]).strip()
    normalized_name = normalize_name(full_name)

    ofac_matches = fuzzy_watchlist_search(normalized_name, MOCK_OFAC_LIST, threshold_fuzzy=75)

    pep_hits = pep_search(normalized_name)

    text_fields = [full_name, applicant.get("address_identification_document",""), meta.get("note","")]
    adv = adverse_media_check(text_fields)

    device = device_risk_simulator(meta.get("user_agent"))

    score = 10
    for m in ofac_matches:
        if m["match_type"] == "exact":
            score += 70
        elif m["match_type"] == "fuzzy":
            score += 35 * (m["match_score"]/100)  # scaled by score
    if pep_hits:
        score += 25 * max(1, min(2, len(pep_hits)))
    score += adv["severity"]
    score += device["device_risk_score"] * 0.4
    aml_risk_score = int(max(0, min(100, round(score))))

    recommendation = {"decision": "approve", "reason_codes": [], "explain": ""}
    if any(m["match_type"] == "exact" and (m["match_score"] >= 95 or m["match_type"]=="exact") for m in ofac_matches):
        recommendation["decision"] = "decline"
        recommendation["reason_codes"].append("OFAC_EXACT_HIT")
        recommendation["explain"] = "Exact sanctions list match"
    elif aml_risk_score >= 70 or pep_hits or (adv["severity"] >= 60) or device["device_risk_score"] > 80:
        recommendation["decision"] = "review"
        if pep_hits:
            recommendation["reason_codes"].append("PEP_MATCH")
        if adv["severity"] >= 60:
            recommendation["reason_codes"].append("ADVERSE_MEDIA_HIGH")
        if device["device_risk_score"] > 80:
            recommendation["reason_codes"].append("DEVICE_HIGH_RISK")
        if aml_risk_score >= 70:
            recommendation["reason_codes"].append("AML_HIGH_SCORE")
        recommendation["explain"] = "One or more risk indicators triggered review"
    else:
        recommendation["decision"] = "approve"
        recommendation["explain"] = "No high-risk findings"

    response = {
        "transaction_id": tx,
        "status": "complete",
        "applicant_name": full_name,
        "normalized_name": normalized_name,
        "scores": {
            "aml_risk_score": aml_risk_score,
            "device_risk_score": device["device_risk_score"]
        },
        "sanctions": {
            "watchlist_hits": ofac_matches,
            "checked_lists": ["OFAC_SDN", "UN", "EU_LIST"]  # mocked
        },
        "pep": {
            "pep_hits": pep_hits
        },
        "adverse_media": adv,
        "device": device,
        "recommendation": recommendation,
        "audit": {
            "checked_on": datetime.datetime.utcnow().isoformat() + "Z",
            "latency_ms": random.randint(50, 400),
            "raw_inputs_hash": hashlib.sha1(str(applicant).encode()).hexdigest(),
        }
    }
    return response
sample = {
        "id_identification_document": "K12-34-5678",
        "name_identification_document": "CARON ELIZABETH",
        "lastname_identification_document": "SAMPLE",
        "address_identification_document": "123 NORTH STREET, APT. 2, TOPEKA, KS 66612-1234"
    }
