#!/usr/bin/env python3
"""Validate the Topic Card 06 MFI OpenAPI specification and Living RTM.

Checks performed:
  1. specs/openapi/mfi_api_v1.yaml loads through yaml.safe_load and has the
     required OpenAPI 3.0.3 structure, operations, headers, error contracts,
     and resolvable internal $refs.
  2. rtm/living_rtm.csv has the exact required columns, non-empty cells,
     all FR-01..FR-08 and NFR-01..NFR-06 rows, valid diagram paths, valid
     database table names, valid OpenAPI endpoint/method references, and
     test ID coverage for TC-01..TC-10.

Exit code 0 means every check passed.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - dependency guard
    print(f"FAIL: PyYAML is required: {exc}")
    sys.exit(1)


ROOT = Path(__file__).resolve().parent.parent
OPENAPI_PATH = ROOT / "specs" / "openapi" / "mfi_api_v1.yaml"
RTM_PATH = ROOT / "rtm" / "living_rtm.csv"

REQUIRED_COLUMNS = [
    "req_id",
    "category",
    "srs_summary",
    "bpmn_file",
    "bpmn_task",
    "uml_file",
    "uml_artifact",
    "db_table",
    "openapi_endpoint",
    "security_control",
    "test_id",
]

REQUIRED_REQ_IDS = [f"FR-{i:02d}" for i in range(1, 9)] + [
    f"NFR-{i:02d}" for i in range(1, 7)
]

ALLOWED_BPMN_FILES = {"diagrams/mermaid/to_be_bpmn.mmd"}

ALLOWED_UML_FILES = {
    "diagrams/mermaid/uml_class.mmd",
    "diagrams/mermaid/seq_offline_sync.mmd",
    "diagrams/mermaid/state_loan_lifecycle.mmd",
    "diagrams/mermaid/activity_repayment_recon.mmd",
}

ALLOWED_TABLES = {
    "tbl_borrowers",
    "tbl_groups",
    "tbl_group_guarantees",
    "tbl_collateral_assets",
    "tbl_loan_strategies",
    "tbl_loans",
    "tbl_credit_scores",
    "tbl_approval_logs",
    "tbl_amortization_schedules",
    "tbl_repayments",
    "tbl_recon_batches",
    "tbl_audit_logs",
}

REQUIRED_OPERATIONS = {
    "/api/v1/mfi/sync/events": {"post"},
    "/api/v1/mfi/borrowers": {"get"},
    "/api/v1/mfi/groups": {"post", "get"},
    "/api/v1/mfi/strategies": {"get"},
    "/api/v1/mfi/strategies/active": {"put"},
    "/api/v1/mfi/underwriting/score": {"post"},
    "/api/v1/mfi/underwriting/approve": {"post"},
    "/api/v1/mfi/loans": {"get"},
    "/api/v1/mfi/loans/{loan_id}/disburse": {"post"},
    "/api/v1/mfi/repayments/capture": {"post"},
    "/api/v1/mfi/repayments/reconcile": {"post"},
    "/api/v1/mfi/audit/export": {"get"},
    "/api/v1/mfi/audit/verify": {"get"},
    "/api/v1/mfi/dashboard/stats": {"get"},
}

ALL_OPERATIONS = {
    (path, method)
    for path, methods in REQUIRED_OPERATIONS.items()
    for method in methods
}

REQUIRED_HEADERS = {
    "Idempotency-Key",
    "X-Device-Signature",
    "X-User-Role",
    "X-User-Id",
}

REQUIRED_ERROR_CODES = {"400", "401", "403", "409", "422", "503"}
MUTATING_METHODS = {"post", "put", "patch"}
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
TEST_IDS = {f"TC-{i:02d}" for i in range(1, 11)}
ENDPOINT_RE = re.compile(r"^(GET|POST|PUT|PATCH|DELETE)\s+(/\S+)$")
TEST_ID_RE = re.compile(r"^TC-(0[1-9]|10)$")
SECURITY_CONTROL_RE = re.compile(r"^CTRL-\d{2}\b")
PATH_TEMPLATE_RE = re.compile(r"\{([^{}]+)\}")


def split_values(raw: str) -> list[str]:
    """Split a multi-value RTM cell on semicolons or commas."""
    return [part.strip() for part in re.split(r"[;,]", raw) if part.strip()]


def resolve_pointer(document: dict[str, Any], ref: str) -> tuple[bool, Any]:
    """Resolve a local JSON Pointer reference against the OpenAPI document."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return False, None
    current: Any = document
    for raw_part in ref[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return False, None
        else:
            return False, None
    return True, current


def resolve_object(document: dict[str, Any], obj: Any) -> Any:
    """Resolve a $ref object if present."""
    if isinstance(obj, dict) and "$ref" in obj:
        ok, target = resolve_pointer(document, obj["$ref"])
        if ok:
            return target
    return obj


def walk_refs(node: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                refs.append(value)
            else:
                refs.extend(walk_refs(value))
    elif isinstance(node, list):
        for item in node:
            refs.extend(walk_refs(item))
    return refs


def validate_openapi(doc: Any, errors: list[str]) -> None:
    if not isinstance(doc, dict):
        errors.append("OpenAPI document must parse to a mapping.")
        return

    if doc.get("openapi") != "3.0.3":
        errors.append(
            f"OpenAPI version must be 3.0.3; found {doc.get('openapi')!r}."
        )

    info = doc.get("info")
    if not isinstance(info, dict) or not info.get("title") or not info.get("version"):
        errors.append("OpenAPI info.title and info.version are required.")

    paths = doc.get("paths")
    if not isinstance(paths, dict) or not paths:
        errors.append("OpenAPI paths must be a non-empty mapping.")
        return

    components = doc.get("components")
    if not isinstance(components, dict):
        errors.append("OpenAPI components section is required.")
        return

    for ref in set(walk_refs(doc)):
        ok, _ = resolve_pointer(doc, ref)
        if not ok:
            errors.append(f"Unresolvable $ref: {ref}")

    schemas = components.get("schemas")
    if not isinstance(schemas, dict) or not schemas:
        errors.append("OpenAPI components.schemas must be non-empty.")

    parameters = components.get("parameters", {})
    if not isinstance(parameters, dict):
        errors.append("OpenAPI components.parameters must be a mapping.")
        parameters = {}

    defined_header_names: set[str] = set()
    for param_name, param in parameters.items():
        resolved = resolve_object(doc, param)
        if not isinstance(resolved, dict):
            errors.append(f"Parameter component {param_name} is invalid.")
            continue
        if resolved.get("in") == "header" and resolved.get("name"):
            defined_header_names.add(str(resolved["name"]))
        if "name" not in resolved or "in" not in resolved:
            errors.append(f"Parameter component {param_name} needs name and in.")

    missing_headers = sorted(REQUIRED_HEADERS - defined_header_names)
    if missing_headers:
        errors.append(
            "Components.parameters missing required header definitions: "
            + ", ".join(missing_headers)
        )

    for path, methods in REQUIRED_OPERATIONS.items():
        if path not in paths:
            errors.append(f"Required OpenAPI path missing: {path}")
            continue
        path_item = paths[path]
        if not isinstance(path_item, dict):
            errors.append(f"Path item for {path} must be a mapping.")
            continue
        for method in methods:
            if method not in path_item:
                errors.append(f"Required operation missing: {method.upper()} {path}")

    operation_ids: dict[str, str] = {}
    seen_error_codes: set[str] = set()
    used_headers: set[str] = set()

    for path, path_item in paths.items():
        if not isinstance(path, str) or not path.startswith("/"):
            errors.append(f"Invalid path key: {path!r}")
        if not isinstance(path_item, dict):
            continue
        path_level_params = path_item.get("parameters", []) or []
        path_template_params = set(PATH_TEMPLATE_RE.findall(path))

        for method, operation in path_item.items():
            if method not in HTTP_METHODS:
                continue
            if not isinstance(operation, dict):
                errors.append(f"Operation {method.upper()} {path} must be a mapping.")
                continue

            operation_id = operation.get("operationId")
            if not operation_id:
                errors.append(f"Operation {method.upper()} {path} missing operationId.")
            elif operation_id in operation_ids:
                errors.append(
                    f"Duplicate operationId {operation_id!r} on {method.upper()} {path} "
                    f"and {operation_ids[operation_id]}."
                )
            else:
                operation_ids[str(operation_id)] = f"{method.upper()} {path}"

            if not operation.get("tags"):
                errors.append(f"Operation {method.upper()} {path} missing tags.")
            if not operation.get("summary"):
                errors.append(f"Operation {method.upper()} {path} missing summary.")

            responses = operation.get("responses")
            if not isinstance(responses, dict) or not responses:
                errors.append(
                    f"Operation {method.upper()} {path} must define responses."
                )
            else:
                if not any(str(code).startswith("2") for code in responses):
                    errors.append(
                        f"Operation {method.upper()} {path} lacks a 2xx response."
                    )
                for code in responses:
                    code_str = str(code)
                    if not (code_str == "default" or re.fullmatch(r"[1-5][0-9]{2}", code_str)):
                        errors.append(
                            f"Invalid response code {code_str!r} on {method.upper()} {path}."
                        )
                    if code_str in REQUIRED_ERROR_CODES:
                        seen_error_codes.add(code_str)
                    response_obj = resolve_object(doc, responses[code])
                    if not isinstance(response_obj, dict) or not response_obj.get("description"):
                        errors.append(
                            f"Response {code_str} on {method.upper()} {path} needs description."
                        )

            if method in MUTATING_METHODS and not operation.get("requestBody"):
                errors.append(
                    f"Mutating operation {method.upper()} {path} missing requestBody."
                )

            op_param_names: set[str] = set()
            op_path_params: set[str] = set()
            for raw_param in list(path_level_params) + list(
                operation.get("parameters", []) or []
            ):
                param = resolve_object(doc, raw_param)
                if not isinstance(param, dict):
                    errors.append(
                        f"Invalid parameter entry on {method.upper()} {path}."
                    )
                    continue
                name = str(param.get("name", ""))
                location = param.get("in")
                if location == "header":
                    used_headers.add(name)
                    op_param_names.add(name)
                if location == "path":
                    op_path_params.add(name)
                    if param.get("required") is not True:
                        errors.append(
                            f"Path parameter {name} on {method.upper()} {path} "
                            "must be required: true."
                        )

            missing_path_params = sorted(path_template_params - op_path_params)
            if missing_path_params:
                errors.append(
                    f"Path template parameters not defined on {method.upper()} {path}: "
                    + ", ".join(missing_path_params)
                )

            if "X-User-Id" not in op_param_names or "X-User-Role" not in op_param_names:
                errors.append(
                    f"Operation {method.upper()} {path} missing X-User-Id/X-User-Role headers."
                )
            if "X-Device-Signature" not in op_param_names:
                errors.append(
                    f"Operation {method.upper()} {path} missing X-Device-Signature header."
                )
            if method in MUTATING_METHODS and "Idempotency-Key" not in op_param_names:
                errors.append(
                    f"Mutating operation {method.upper()} {path} missing Idempotency-Key header."
                )

    missing_error_codes = sorted(REQUIRED_ERROR_CODES - seen_error_codes)
    if missing_error_codes:
        errors.append(
            "Required error response contracts not used by any operation: "
            + ", ".join(missing_error_codes)
        )

    missing_used_headers = sorted(REQUIRED_HEADERS - used_headers)
    if missing_used_headers:
        errors.append(
            "Required headers not referenced by any operation: "
            + ", ".join(missing_used_headers)
        )

    responses_components = components.get("responses", {})
    if not isinstance(responses_components, dict):
        errors.append("OpenAPI components.responses must be a mapping.")
    else:
        for code in REQUIRED_ERROR_CODES:
            found = False
            for response in responses_components.values():
                if not isinstance(response, dict):
                    continue
                desc = str(response.get("description", ""))
                if f"HTTP {code}" in desc or desc.startswith(
                    {
                        "400": "Bad Request",
                        "401": "Unauthorized",
                        "403": "Forbidden",
                        "409": "Conflict",
                        "422": "Unprocessable Entity",
                        "503": "Service Unavailable",
                    }[code]
                ):
                    found = True
                    break
            if not found:
                errors.append(
                    f"No reusable component response appears to describe HTTP {code}."
                )


def validate_rtm(doc: dict[str, Any], errors: list[str]) -> tuple[int, set[str], set[str]]:
    if not RTM_PATH.is_file():
        errors.append(f"RTM file not found: {RTM_PATH}")
        return 0, set(), set()

    with RTM_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        if fieldnames != REQUIRED_COLUMNS:
            missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
            extra = [c for c in fieldnames if c not in REQUIRED_COLUMNS]
            if missing:
                errors.append("RTM missing required columns: " + ", ".join(missing))
            if extra:
                errors.append("RTM has unexpected columns: " + ", ".join(extra))
            if not missing and not extra:
                errors.append("RTM column order does not match required schema.")
        rows = list(reader)

    if not rows:
        errors.append("RTM contains no data rows.")
        return 0, set(), set()

    paths = doc.get("paths", {}) if isinstance(doc, dict) else {}
    seen_req_ids: set[str] = set()
    seen_tables: set[str] = set()
    referenced_operations: set[tuple[str, str]] = set()
    seen_test_ids: set[str] = set()
    valid_rows = 0

    for row_index, row in enumerate(rows, start=2):
        row_label = f"RTM row {row_index}"
        if None in row:
            errors.append(f"{row_label} has extra unheaded CSV fields.")
            continue

        req_id = (row.get("req_id") or "").strip()
        if req_id:
            row_label = f"RTM row {row_index} ({req_id})"
            if req_id in seen_req_ids:
                errors.append(f"Duplicate req_id in RTM: {req_id}")
            seen_req_ids.add(req_id)

        row_has_error = False
        for column in REQUIRED_COLUMNS:
            value = (row.get(column) or "").strip()
            if not value:
                errors.append(f"{row_label}: empty cell in column '{column}'.")
                row_has_error = True

        if row_has_error:
            continue

        category = row["category"].strip()
        expected_category = "Functional" if req_id.startswith("FR-") else "Non-Functional"
        if category not in {"Functional", "Non-Functional"}:
            errors.append(f"{row_label}: invalid category '{category}'.")
        elif req_id in REQUIRED_REQ_IDS and category != expected_category:
            errors.append(
                f"{row_label}: category '{category}' does not match {expected_category}."
            )

        for bpmn_path in split_values(row["bpmn_file"]):
            if bpmn_path not in ALLOWED_BPMN_FILES:
                errors.append(f"{row_label}: invalid bpmn_file '{bpmn_path}'.")

        for uml_path in split_values(row["uml_file"]):
            if uml_path not in ALLOWED_UML_FILES:
                errors.append(f"{row_label}: invalid uml_file '{uml_path}'.")

        tables = split_values(row["db_table"])
        if not tables:
            errors.append(f"{row_label}: db_table contains no table names.")
        for table in tables:
            seen_tables.add(table)
            if table not in ALLOWED_TABLES:
                errors.append(f"{row_label}: invalid db_table '{table}'.")

        endpoints = split_values(row["openapi_endpoint"])
        if not endpoints:
            errors.append(f"{row_label}: openapi_endpoint contains no endpoints.")
        for endpoint in endpoints:
            match = ENDPOINT_RE.match(endpoint)
            if not match:
                errors.append(
                    f"{row_label}: invalid openapi_endpoint format '{endpoint}'."
                )
                continue
            method = match.group(1).lower()
            path = match.group(2)
            if path not in paths:
                errors.append(
                    f"{row_label}: endpoint path '{path}' not found in mfi_api_v1.yaml."
                )
                continue
            if method not in paths[path]:
                errors.append(
                    f"{row_label}: operation {method.upper()} {path} not found in mfi_api_v1.yaml."
                )
                continue
            referenced_operations.add((path, method))

        if not SECURITY_CONTROL_RE.match(row["security_control"].strip()):
            errors.append(
                f"{row_label}: security_control must start with a CTRL-NN identifier."
            )

        test_ids = split_values(row["test_id"])
        if not test_ids:
            errors.append(f"{row_label}: test_id contains no test IDs.")
        for test_id in test_ids:
            seen_test_ids.add(test_id)
            if not TEST_ID_RE.match(test_id):
                errors.append(f"{row_label}: invalid test_id '{test_id}'.")

        valid_rows += 1

    missing_req_ids = [rid for rid in REQUIRED_REQ_IDS if rid not in seen_req_ids]
    if missing_req_ids:
        errors.append("RTM missing required requirement rows: " + ", ".join(missing_req_ids))
    extra_req_ids = sorted(seen_req_ids - set(REQUIRED_REQ_IDS))
    if extra_req_ids:
        errors.append("RTM contains unknown requirement rows: " + ", ".join(extra_req_ids))

    missing_tests = sorted(TEST_IDS - seen_test_ids)
    if missing_tests:
        errors.append("RTM missing test ID coverage: " + ", ".join(missing_tests))
    extra_tests = sorted(seen_test_ids - TEST_IDS)
    if extra_tests:
        errors.append("RTM contains unknown test IDs: " + ", ".join(extra_tests))

    missing_ops = sorted(
        f"{method.upper()} {path}" for path, method in (ALL_OPERATIONS - referenced_operations)
    )
    if missing_ops:
        errors.append(
            "OpenAPI operations not referenced by any RTM row: " + ", ".join(missing_ops)
        )

    return len(rows), seen_tables, referenced_operations


def main() -> int:
    errors: list[str] = []

    try:
        with OPENAPI_PATH.open("r", encoding="utf-8") as handle:
            doc = yaml.safe_load(handle)
    except FileNotFoundError:
        errors.append(f"OpenAPI file not found: {OPENAPI_PATH}")
        doc = None
    except yaml.YAMLError as exc:
        errors.append(f"OpenAPI YAML parse error: {exc}")
        doc = None

    if doc is not None:
        validate_openapi(doc, errors)
    else:
        doc = {}

    row_count, seen_tables, referenced_operations = validate_rtm(doc, errors)

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        print(f"\nRTM verification FAILED with {len(errors)} error(s).")
        return 1

    print(f"PASS: OpenAPI 3.0.3 spec valid ({OPENAPI_PATH.relative_to(ROOT)}).")
    print(
        f"PASS: {len(ALL_OPERATIONS)} required API operations and error contracts "
        "400/401/403/409/422/503 present."
    )
    print(
        "PASS: Headers Idempotency-Key, X-Device-Signature, X-User-Role, "
        "X-User-Id defined and applied."
    )
    print(
        f"PASS: RTM CSV valid with {row_count} rows covering "
        "FR-01..FR-08 and NFR-01..NFR-06."
    )
    print(
        f"PASS: {len(seen_tables)} valid DB tables referenced; "
        f"{len(referenced_operations)}/{len(ALL_OPERATIONS)} OpenAPI operations traced."
    )
    print("PASS: Test ID coverage complete for TC-01..TC-10.")
    print("\nRTM verification PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
