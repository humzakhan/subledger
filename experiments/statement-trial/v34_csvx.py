"""Twelve fictional CSV dialects and bounded OFX/QFX round trips.

Exports preserve canonical signed cash-flow amounts (credit positive even on cards).
Card statement balances separately use amount-owed convention. Mapping sidecars
declare encoding, dates, signs and currency explicitly. Never infer currency from $.
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

FIELDS = ("id", "account", "post_date", "trans_date", "amount", "currency", "description")


def dialects() -> dict[str, dict]:
    result = {}
    for i in range(12):
        french = i in (2, 5, 8, 11)
        mode = "columns" if i in (1, 4, 7, 10) else "parentheses" if i == 9 else "signed"
        keys = ["id", "account", "post_date", "trans_date", "currency", "description"]
        keys += ["debit", "credit"] if mode == "columns" else ["amount"]
        fr = {"id":"Identifiant", "account":"Compte", "post_date":"Date comptable", "trans_date":"Date opération",
              "currency":"Devise", "description":"Libellé", "debit":"Débit", "credit":"Crédit", "amount":"Montant"}
        result[f"csv{i:02d}"] = {
            "id": f"csv{i:02d}", "format":"csv", "delimiter": (",", ";", "\t", "|")[i % 4],
            "decimal_comma": i in (2, 5, 8, 11), "amount_mode":mode,
            "date_format": "%d/%m/%Y" if french else ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y")[i % 3],
            "encoding":"utf-8-sig" if i == 0 else "latin-1" if i == 8 else "utf-8",
            "columns": {k: fr[k] if french else k for k in keys}, "trailing_summary":i == 6,
            "column_order":keys,
            "sign_convention":"holder_cashflow_credit_positive", "currency_source":"explicit_currency_column",
            "description_encoding":"ascii-backslash-escapes" if i == 8 else "unicode",
        }
    # The requested semicolon + decimal comma combination is explicit.
    result["csv05"]["delimiter"] = ";"
    result["csv03"]["delimiter"] = ","
    return result


DIALECTS = dialects()
for _id, _format in (("ofx102", "ofx1"), ("ofx2", "ofx2"), ("qfx", "qfx")):
    DIALECTS[_id] = {"id":_id, "format":_format, "encoding":"utf-8",
                     "sign_convention":"holder_cashflow_credit_positive", "currency_source":"CURDEF"}


def canonical(row: dict) -> dict[str, str]:
    return {k: row[k] for k in FIELDS}


def _number(value: str, spec: dict, index: int) -> str:
    d = Decimal(value)
    value = str(abs(d))
    if spec["decimal_comma"]:
        value = value.replace(".", ",")
    if d < 0:
        if spec["amount_mode"] == "parentheses":
            return f"({value})"
        return "-" + value
    return value


def _parse_number(value: str, spec: dict) -> str:
    value = value.strip()
    if not value:
        return "0"
    negative = value.startswith("(") or value.endswith("-")
    value = value.strip("()").removesuffix("-")
    if spec["decimal_comma"]:
        value = value.replace(" ", "").replace(",", ".")
    d = Decimal(value)
    return str(-d if negative else d)


def write_export(path: Path, rows: list[dict], spec: dict, *, account: str, currency: str,
                 period_start: str, period_end: str, closing: str) -> dict:
    """Write one export and its complete mapping truth; input is one bounded account/cut."""
    path.parent.mkdir(parents=True, exist_ok=True)
    spec = {**spec, "account":account, "currency":currency, "period_start":period_start,
            "period_end":period_end, "closing":closing, "schema":"export-dialect-3"}
    debt = spec["account_product"] in ("credit_card", "line_of_credit", "heloc")
    spec["export_closing"] = str(-Decimal(closing) if debt and Decimal(closing) != 0 else Decimal(closing))
    spec["balance_convention"] = "holder_net_position_credit_positive"
    edges = {e for e in spec.get("edge_ids", ()) if not e.startswith("CSV-")}
    if spec["format"] == "csv":
        if spec["encoding"] == "utf-8-sig": edges.add("CSV-BOM")
        if spec["encoding"] == "latin-1": edges.add("CSV-LATIN1")
        if spec["trailing_summary"]: edges.add("CSV-SUMMARY")
        if spec["delimiter"] == ";" and spec["decimal_comma"] and (rows or spec["trailing_summary"]): edges.add("CSV-SEMICOLON-COMMA")
        if spec["description_encoding"] == "unicode" and any("\n" in row["description"] for row in rows): edges.add("CSV-MULTILINE")
        if spec["delimiter"] == "," and any("," in row["description"] for row in rows): edges.add("CSV-QUOTED-COMMA")
        if spec["amount_mode"] == "mixed" and {i % 2 for i, row in enumerate(rows) if Decimal(row["amount"]) < 0} == {0, 1}:
            edges.add("CSV-MIXED-SIGNS")
    spec["edge_ids"] = sorted(edges)
    if spec["format"] == "csv":
        with path.open("w", encoding=spec["encoding"], newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[spec["columns"][k] for k in spec["column_order"]], delimiter=spec["delimiter"], lineterminator="\n")
            writer.writeheader()
            for i, row in enumerate(rows):
                r = canonical(row)
                if spec["encoding"] == "latin-1":
                    # A reversible transport escape preserves all Unicode, unlike errors=replace.
                    r["description"] = r["description"].encode("unicode_escape").decode("ascii")
                for k in ("post_date", "trans_date"):
                    r[k] = datetime.strptime(r[k], "%Y-%m-%d").strftime(spec["date_format"])
                if spec["amount_mode"] == "columns":
                    d = Decimal(r.pop("amount"))
                    r["debit"] = _number(str(-d), spec, i) if d < 0 else ""
                    r["credit"] = _number(str(d), spec, i) if d >= 0 else ""
                else:
                    r["amount"] = _number(r["amount"], spec, i)
                writer.writerow({h:r[k] for k, h in spec["columns"].items()})
            if spec["trailing_summary"]:
                writer.writerow({spec["columns"]["id"]:"SUMMARY", spec["columns"]["description"]:"Closing balance",
                                 spec["columns"]["amount"]:_number(spec["export_closing"], spec, 0)})
    else:
        _write_ofx(path, rows, spec)
    sidecar = path.with_suffix(".dialect.json")
    sidecar.write_text(json.dumps(spec, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    return spec


def parse_export(path: Path, spec: dict) -> list[dict]:
    if path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError("export exceeds 128 MiB parser bound")
    if spec["format"] != "csv":
        return _parse_ofx(path, spec)
    result = []
    csv.field_size_limit(1024 * 1024)
    with path.open(encoding=spec["encoding"], newline="") as f:
        reader = csv.DictReader(f, delimiter=spec["delimiter"])
        if reader.fieldnames != [spec["columns"][k] for k in spec["column_order"]]:
            raise ValueError("CSV headers differ from mapping truth")
        summary_seen = False
        for raw in reader:
            r = {k:raw[h] for k, h in spec["columns"].items()}
            if r["id"] == "SUMMARY":
                if not spec["trailing_summary"] or summary_seen:
                    raise ValueError("unexpected summary")
                summary_seen = True
                if Decimal(_parse_number(r["amount"], spec)) != Decimal(spec["export_closing"]):
                    raise ValueError("summary balance mismatch")
                continue
            if summary_seen:
                raise ValueError("rows after summary")
            for k in ("post_date", "trans_date"):
                r[k] = datetime.strptime(r[k], spec["date_format"]).date().isoformat()
            if spec["amount_mode"] == "columns":
                if r["credit"] and r["debit"]:
                    raise ValueError("both debit and credit populated")
                r["amount"] = str(Decimal(_parse_number(r.pop("credit"), spec)) - Decimal(_parse_number(r.pop("debit"), spec)))
            else:
                r["amount"] = _parse_number(r["amount"], spec)
            if spec["encoding"] == "latin-1":
                r["description"] = r["description"].encode("ascii").decode("unicode_escape")
            # Preserve exact scale using the account currency table supplied in the sidecar.
            r["amount"] = format(Decimal(r["amount"]), f".{spec['minor_units']}f")
            result.append(canonical(r))
        if spec["trailing_summary"] and not summary_seen:
            raise ValueError("missing summary")
    return result


def _write_ofx(path: Path, rows: list[dict], spec: dict) -> None:
    sgml = spec["format"] == "ofx1"
    card = spec["account_product"] == "credit_card"
    message, response, statement, account_tag = (("CREDITCARDMSGSRSV1", "CCSTMTTRNRS", "CCSTMTRS", "CCACCTFROM") if card else
                                                ("BANKMSGSRSV1", "STMTTRNRS", "STMTRS", "BANKACCTFROM"))
    def leaf(tag: str, value: str) -> str:
        return f"<{tag}>{escape(value)}" + ("\n" if sgml else f"</{tag}>")
    body = "<OFX><SIGNONMSGSRSV1><SONRS><STATUS>" + leaf("CODE", "0") + leaf("SEVERITY", "INFO")
    body += "</STATUS>" + leaf("DTSERVER", spec["period_end"].replace("-", "")) + leaf("LANGUAGE", "ENG")
    if spec["format"] == "qfx":
        body += "<FI>" + leaf("ORG", "FICTIONAL DATASET ONLY") + leaf("FID", "00000") + "</FI>" + leaf("INTU.BID", "00000")
    body += f"</SONRS></SIGNONMSGSRSV1><{message}><{response}>" + leaf("TRNUID", "1")
    body += "<STATUS>" + leaf("CODE", "0") + leaf("SEVERITY", "INFO") + f"</STATUS><{statement}>"
    body += leaf("CURDEF", spec["currency"]) + f"<{account_tag}>"
    if not card:
        body += leaf("BANKID", "000000000")
    body += leaf("ACCTID", spec["account"])
    if not card:
        account_type = "SAVINGS" if spec["account_product"] == "savings" else "CREDITLINE" if spec["account_product"] in ("line_of_credit", "heloc") else "CHECKING"
        body += leaf("ACCTTYPE", account_type)
    body += f"</{account_tag}><BANKTRANLIST>"
    body += leaf("DTSTART", spec["period_start"].replace("-", "")) + leaf("DTEND", spec["period_end"].replace("-", ""))
    for r in rows:
        body += "<STMTTRN>" + leaf("TRNTYPE", "CREDIT" if Decimal(r["amount"]) >= 0 else "DEBIT")
        body += leaf("DTPOSTED", r["post_date"].replace("-", "")) + leaf("DTUSER", r["trans_date"].replace("-", ""))
        body += leaf("TRNAMT", r["amount"]) + leaf("FITID", r["id"]) + leaf("MEMO", r["description"]) + "</STMTTRN>"
    body += "</BANKTRANLIST><LEDGERBAL>" + leaf("BALAMT", spec["export_closing"])
    body += leaf("DTASOF", spec["period_end"].replace("-", "")) + f"</LEDGERBAL></{statement}></{response}></{message}></OFX>"
    header = ("OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nSECURITY:NONE\nENCODING:UTF-8\nCHARSET:NONE\nCOMPRESSION:NONE\nOLDFILEUID:NONE\nNEWFILEUID:NONE\n\n" if sgml else
              '<?xml version="1.0" encoding="UTF-8"?>\n<?OFX OFXHEADER="200" VERSION="211" SECURITY="NONE" OLDFILEUID="NONE" NEWFILEUID="NONE"?>\n')
    path.write_text(header + body + "\n", encoding="utf-8", newline="\n")


def _parse_ofx(path: Path, spec: dict) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    text = text[text.index("<OFX>"):]
    if "<!" in text:
        raise ValueError("DTD/entities forbidden")
    if spec["format"] == "ofx1":
        # Only scalar leaves are unclosed in OFX 1.02; escaping protects MEMO tags.
        text = re.sub(r"<([A-Z0-9]+)>([^<]*)(?=<)",
                      lambda m: f"<{m[1]}>{m[2].removesuffix(chr(10))}</{m[1]}>" if m[2] else m[0], text)
    root = ET.fromstring(text)
    if root.findtext(".//CURDEF") != spec["currency"] or root.findtext(".//ACCTID") != spec["account"]:
        raise ValueError("OFX account/currency mismatch")
    if root.findtext(".//LEDGERBAL/BALAMT") != spec["export_closing"]:
        raise ValueError("OFX closing mismatch")
    if spec["account_product"] == "credit_card":
        if root.find(".//CREDITCARDMSGSRSV1/CCSTMTTRNRS/CCSTMTRS/CCACCTFROM") is None:
            raise ValueError("missing OFX credit-card aggregate")
    else:
        expected_type = "SAVINGS" if spec["account_product"] == "savings" else "CREDITLINE" if spec["account_product"] in ("line_of_credit", "heloc") else "CHECKING"
        if root.findtext(".//BANKACCTFROM/ACCTTYPE") != expected_type:
            raise ValueError("OFX account type mismatch")
    result = []
    for txn in root.findall(".//STMTTRN"):
        def field(k: str) -> str:
            value = txn.findtext(k)
            if value is None:
                raise ValueError(f"missing OFX {k}")
            return value
        result.append({"id":field("FITID"), "account":spec["account"],
                       "post_date":datetime.strptime(field("DTPOSTED"), "%Y%m%d").date().isoformat(),
                       "trans_date":datetime.strptime(field("DTUSER"), "%Y%m%d").date().isoformat(),
                       "amount":field("TRNAMT"), "currency":spec["currency"], "description":field("MEMO")})
    return result
