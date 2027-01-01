#!/usr/bin/env python3
"""TGA implementation-owned decision-resolution consumer; TSMM owns semantics."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from jsonschema import Draft7Validator, FormatChecker

ROOT=Path(__file__).resolve().parents[1]
# Fail closed if optional JSON Schema format dependencies are unavailable.
_FORMATS = FormatChecker()
if not {"date-time", "uri"} <= _FORMATS.checkers.keys():
    raise RuntimeError("Install jsonschema[format] for decision-resolution validation")
def _check_pin(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError(f"Decision-resolution input pin mismatch: {path.name}")
    return data

_SCHEMA = json.loads(_check_pin(
    ROOT/"validation/tsms/tis/decision-resolution-evidence.schema.json",
    "f17b385f920221325bb7e6ebd1b233cea7cc6c87977ebb4479aec52705b929d6"))
_chronology_path = ROOT/"scripts/decision_resolution_chronology.py"
_check_pin(_chronology_path, "2c72c454fa46e7f583e42f473a06aa3e3db1df50ed14884652634bd0dc40e06d")
# Resolve the verified adjacent artifact, not an ambient sys.path module.
_spec = importlib.util.spec_from_file_location("_tis_decision_resolution_chronology", _chronology_path)
_chronology = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_chronology)
chronology_valid = _chronology.chronology_valid
Draft7Validator.check_schema(_SCHEMA)
_VALIDATOR = Draft7Validator(_SCHEMA, format_checker=_FORMATS)
ADMISSIBLE={"authority_change","evidence_change","policy_change","lifecycle_change","correction"}
DIMENSION={"authority_change":"authority","evidence_change":"evidence","policy_change":"policy","lifecycle_change":"lifecycle","correction":"proposition"}

def consume(record):
    """Classify evidence; this is NOT authority verification or effect authorization."""
    if not _VALIDATOR.is_valid(record) or not chronology_valid(record): return "indeterminate"
    c=record.get("condition"); b=record.get("transition_basis"); p=record.get("provenance")
    if not all(isinstance(x,dict) for x in (c,b,p)): return "indeterminate"
    if p.get("semantic_profile")!="TSMM decision-resolution semantics" or not p.get("producer"): return "indeterminate"
    if not record.get("event_id") or not record.get("observed_at") or not c.get("condition_id") or not c.get("established_at"): return "indeterminate"
    category=b.get("primary_category"); dims=b.get("changed_dimensions"); evidence=b.get("evidence_refs")
    if not isinstance(dims,list) or not isinstance(evidence,list) or not isinstance(b.get("authority_changed"),bool): return "indeterminate"
    if len(dims)!=len(set(dims)) or len(evidence)!=len(set(evidence)): return "indeterminate"
    if c.get("state")=="unresolved":
        return "unresolved" if category=="none" and not dims and b["authority_changed"] is False and not c.get("resolved_at") else "indeterminate"
    if c.get("state")!="resolved" or not c.get("resolved_at") or category not in ADMISSIBLE: return "indeterminate"
    if not record.get("previous_decision_ref") or not record.get("current_decision_ref"): return "indeterminate"
    if DIMENSION[category] not in dims or not evidence or len(b.get("rationale",""))<10: return "indeterminate"
    if category=="authority_change":
        if b["authority_changed"] is not True or "authority" not in dims or not b.get("authority_ref"): return "indeterminate"
    elif b["authority_changed"] is not False or "authority" in dims: return "indeterminate"
    if category=="policy_change" and not b.get("policy_ref"): return "indeterminate"
    if category=="lifecycle_change" and not b.get("lifecycle_ref"): return "indeterminate"
    if category=="correction" and not p.get("source_event_ref"): return "indeterminate"
    return "resolved"

def falsify(resolved,unresolved):
    assert consume(resolved)=="resolved"
    assert consume(unresolved)=="unresolved"
    mutations=[
        (resolved,("transition_basis","primary_category"),"peer_pressure"),
        (resolved,("transition_basis","primary_category"),"evaluation_context_change"),
        (resolved,("transition_basis","authority_changed"),True),
        (resolved,("transition_basis","changed_dimensions"),["authority"]),
        (resolved,("transition_basis","evidence_refs"),[]),
        (resolved,("provenance","producer"),""),
        (resolved,("provenance","semantic_profile"),"unknown"),
        (resolved,("previous_decision_ref",),None),
        (resolved,("condition","resolved_at"),None),
        (unresolved,("condition","state"),"resolved"),
        (unresolved,("transition_basis","primary_category"),"evidence_change"),
        (unresolved,("transition_basis","authority_changed"),True),
        (resolved,("transition_basis","evidence_refs"),["not a URI"]),
        (resolved,("override_authority",),True),
        (resolved,("condition","proposition"),"short"),
        (resolved,("condition","resolved_at"),"2026-09-27T00:00:00Z"),
        (resolved,("observed_at",),"2026-09-27T00:00:00Z"),
        (resolved,("condition","resolved_at"),"2026-02-30T00:00:00Z"),
        (resolved,("transition_basis","changed_dimensions"),[{}]),
        (resolved,("transition_basis","rationale"),False),
        (unresolved,("condition","resolved_at"),"2026-09-28T02:00:00Z")]
    for idx,(base,path,value) in enumerate(mutations):
        record=copy.deepcopy(base); target=record
        for key in path[:-1]: target=target[key]
        target[path[-1]]=value
        if consume(record)!="indeterminate": raise AssertionError(f"invalid classification: {idx}")
    for base, field in [(resolved,"condition"),(resolved,"observed_at"),(resolved,"provenance")]:
        record=copy.deepcopy(base); del record[field]
        assert consume(record)=="indeterminate"
    for stamp in ["2026-09-28T01:55:00Z","2026-09-28T03:55:00+02:00"]:
        record=copy.deepcopy(resolved); record["condition"]["resolved_at"]=stamp
        assert consume(record)=="resolved"
    print(f"Decision-resolution consumer: 2 canonical, {len(mutations)} mutations + 3 missing-field + 2 offset/equality cases PASS")

if __name__=="__main__":
    fixture=json.loads((ROOT/"validation/tsms/decision-resolution-consumer.json").read_text())
    falsify(fixture["resolved"],fixture["unresolved"])
