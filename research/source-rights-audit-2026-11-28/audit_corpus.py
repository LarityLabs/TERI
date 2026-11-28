#!/usr/bin/env python3
"""Read-only per-file provenance/license evidence audit for TERRY v0.0.3.

Reads the committed baseline manifest, Aiwnios ZIP, and pinned TempleOS source
tree. Writes metadata only; never writes corpus/source/model files or snippets.
Run from the repository root: python research/source-rights-audit-2026-11-28/audit_corpus.py
"""
from __future__ import annotations
import csv, hashlib, json, pathlib, zipfile, collections, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent
MANIFEST = ROOT / "baseline/TERRY-v003/manifest.json"
ARCHIVE = ROOT / "baseline/Aiwnios-main.zip"
PINNED = ROOT / "templeos/research/interactive-compiler-include-audit-20261128T081617-1572df/source"

def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def normalize_eol(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")

def safe_text(b: bytes) -> str:
    return b.decode("utf-8", errors="ignore")

with zipfile.ZipFile(ARCHIVE) as z:
    members = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    license_names = ["Aiwnios-main/LICENSE", "Aiwnios-main/Doc/Credits.DD",
        "Aiwnios-main/Community/blazeitfgt/LICENSE.DD",
        "Aiwnios-main/Community/TempleCraft/LICENSE",
        "Aiwnios-main/Community/TempleCraft/README.md",
        "Aiwnios-main/Community/TOOM/README.md",
        "Aiwnios-main/Community/CPM/README.MD",
        "Aiwnios-main/Community/CPM/A/0/README.txt",
        "Aiwnios-main/Community/blazeitfgt/Models/README.md"]
    notices = {n: {"sha256": sha(members[n]), "bytes": len(members[n])}
               for n in license_names if n in members}
    credits = safe_text(members.get("Aiwnios-main/Doc/Credits.DD", b""))

manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
pin_paths = {}
pin_basenames = {}
for p in PINNED.rglob("*"):
    if p.is_file():
        rel = p.relative_to(PINNED).as_posix()
        pin_paths.setdefault(rel.lower(), []).append(p)
        pin_basenames.setdefault(p.name.lower(), []).append(p)

evidence = {
 "AIWNIOS_ROOT_BSD3": {"kind":"local_notice", "member":"Aiwnios-main/LICENSE", "sha256":notices.get("Aiwnios-main/LICENSE",{}).get("sha256"), "scope":"repository root notice; no commit identity accompanies supplied ZIP"},
 "TEMPLEOS_CREDITS": {"kind":"local_credit_claims", "member":"Aiwnios-main/Doc/Credits.DD", "sha256":notices.get("Aiwnios-main/Doc/Credits.DD",{}).get("sha256"), "scope":"credit statements and exceptions are leads, not file-level license grants"},
 "BLAZE_CUSTOM_GRANT": {"kind":"local_license", "member":"Aiwnios-main/Community/blazeitfgt/LICENSE.DD", "sha256":notices.get("Aiwnios-main/Community/blazeitfgt/LICENSE.DD",{}).get("sha256"), "scope":"explicit subtree grant; unusual condition requires legal review"},
 "TEMPLECRAFT_GPL3": {"kind":"local_license", "member":"Aiwnios-main/Community/TempleCraft/LICENSE", "sha256":notices.get("Aiwnios-main/Community/TempleCraft/LICENSE",{}).get("sha256"), "scope":"explicit GPLv3 notice for this community subtree"},
 "TOOM_README": {"kind":"project_description", "member":"Aiwnios-main/Community/TOOM/README.md", "sha256":notices.get("Aiwnios-main/Community/TOOM/README.md",{}).get("sha256"), "scope":"describes TempleOS source port of DOOM; no license file located in supplied ZIP"},
 "CPM_BDSC_PD": {"kind":"third_party_release_claim", "member":"Aiwnios-main/Community/CPM/A/0/README.txt", "sha256":notices.get("Aiwnios-main/Community/CPM/A/0/README.txt",{}).get("sha256"), "scope":"BDS C release statement; does not expressly license CPM .HC wrappers"},
 "CPM_README": {"kind":"project_description", "member":"Aiwnios-main/Community/CPM/README.MD", "sha256":notices.get("Aiwnios-main/Community/CPM/README.MD",{}).get("sha256"), "scope":"two CPM .HC inputs; scope of BDS C PD statement not established"},
 "NO_ARCHIVE_COMMIT": {"kind":"provenance_gap", "scope":"supplied Aiwnios-main.zip has no recorded upstream commit/ref in corpus manifest"},
 "UPSTREAM_AIWNOS": {"kind":"official_repository_page", "url":"https://github.com/aiwnios/Aiwnios", "scope":"current repository advertises BSD-3-Clause; not a version binding for supplied archive"},
 "UPSTREAM_TOOM": {"kind":"official_repository_page", "url":"https://github.com/Church-of-Templeos/TOOM", "scope":"official project page describes a TempleOS source port of DOOM; retrieved listing showed no license notice, but archive revision is unknown"},
 "UPSTREAM_DOOM": {"kind":"upstream_license", "url":"https://github.com/id-Software/DOOM", "scope":"official id Software source repository labels source GPL-2.0; no file-level derivation mapping from TOOM performed"},
 "UPSTREAM_FREEDOOM": {"kind":"upstream_license", "url":"https://github.com/freedoom/freedoom", "scope":"official project reports BSD-3-Clause; Freedoom WAD assets are not .HC/.HH corpus members"},
 "UPSTREAM_TEMPLECRAFT": {"kind":"official_repository_page", "url":"https://github.com/Wircea/TempleCraft", "scope":"official project page identifies GPL-3.0; archive subtree has its own GPL text"},
 "UPSTREAM_EXODUS_COMMUNITY": {"kind":"official_repository_context", "url":"https://github.com/aiwnios/EXODUS", "scope":"archived EXODUS page describes HolyIRC and Satania-buddy in T:/Community and identifies a repository-level Zlib license; it does not bind the Aiwnios-main ZIP copies to a specific revision"},
 "GITHUB_NO_LICENSE_GUIDANCE": {"kind":"official_platform_guidance", "url":"https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository", "scope":"absence of a license is not evidence of a grant; this audit records no-known-license rather than a legal conclusion"},
}

credit_terms = {
 "FONT_STD": ["font", "freedos"], "FONT_CYRILLIC": ["cyrillic", "without permission"],
 "ATA_SOURCE": ["ata", "linux"], "HEAP_SOURCE": ["heap", "ticketmaster"],
 "LZW_SOURCE": ["lzw", "magazine"], "ODE_NUMERICAL_RECIPES": ["adaptive rk", "numerical recipes"],
 "PHOTO_ASSETS": ["mountain", "wolf", "public-domain-photos"], "PCIDB": ["pci", "database"],
 "KJV_GUTENBERG": ["king james", "project gutenberg"], "WEBSTER_GUTENBERG": ["webster", "project gutenberg"],
 "BORLAND_SPEAKER": ["borland", "speaker"], "PS2_INPUT": ["ps/2", "internet"],
}
credit_evidence_ids = []
for eid, terms in credit_terms.items():
    if all(t in credits.lower() for t in terms):
        evidence[eid] = {"kind":"credit_exception_lead", "member":"Aiwnios-main/Doc/Credits.DD", "sha256":notices.get("Aiwnios-main/Doc/Credits.DD",{}).get("sha256"), "scope":"credit text mentions this exception; precise corpus-file mapping not independently proven"}
        credit_evidence_ids.append(eid)

rows=[]
for path, expected_sha, split, byte_count in manifest:
    rel=path.removeprefix("Aiwnios-main/")
    raw=members.get(path)
    archive_sha=sha(raw) if raw is not None else None
    pin_candidates=pin_paths.get(rel.lower(), [])
    pin_path=pin_candidates[0] if pin_candidates else None
    pin_bytes=pin_path.read_bytes() if pin_path else None
    pin_status="no_same_path_candidate"
    pin_sha=sha(pin_bytes) if pin_bytes is not None else None
    normalized=False
    if pin_bytes is not None:
        if pin_sha == expected_sha: pin_status="exact_sha256_match"
        elif normalize_eol(pin_bytes)==normalize_eol(raw or b""): pin_status="newline_normalized_match"; normalized=True
        else: pin_status="same_path_different_bytes"
    basename_matches=pin_basenames.get(pathlib.PurePosixPath(rel).name.lower(), [])
    basename_rows=[]
    for bp in basename_matches:
        bb=bp.read_bytes(); bh=sha(bb)
        outcome="exact_sha256_match" if bh==expected_sha else ("newline_normalized_match" if normalize_eol(bb)==normalize_eol(raw or b"") else "different_bytes")
        basename_rows.append({"pinned_path":bp.relative_to(PINNED).as_posix(),"sha256":bh,"outcome":outcome})
    basename_outcomes={x["outcome"] for x in basename_rows}
    if not basename_rows: basename_status="no_basename_candidate"
    elif "exact_sha256_match" in basename_outcomes: basename_status="exact_match_candidate" if len(basename_rows)==1 else "exact_match_among_ambiguous_candidates"
    elif "newline_normalized_match" in basename_outcomes: basename_status="eol_match_candidate" if len(basename_rows)==1 else "eol_match_among_ambiguous_candidates"
    elif len(basename_rows)==1: basename_status="unique_basename_different_bytes"
    else: basename_status="multiple_basename_candidates_different_bytes"
    community=rel.split("/",2)[1] if rel.startswith("Community/") and "/" in rel else ""
    ids=["AIWNIOS_ROOT_BSD3","NO_ARCHIVE_COMMIT"]
    cls="permissive_notice_scope_uncertain"
    status="review_required"
    notes="Root BSD-3-Clause notice exists, but archive revision and inherited/contributed file scope are not established per file."
    low=rel.lower()
    if low.startswith("community/blazeitfgt/"):
        ids=["BLAZE_CUSTOM_GRANT","AIWNIOS_ROOT_BSD3"]; cls="permissive_custom_grant"; status="license_notice_found_review_terms"; notes="Subtree LICENSE.DD found; unusual condition merits legal review; exact upstream provenance not pinned."
    elif low.startswith("community/templecraft/"):
        ids=["TEMPLECRAFT_GPL3","AIWNIOS_ROOT_BSD3"]; cls="copyleft_gpl3"; status="license_notice_found_review_scope"; notes="Explicit subtree GPLv3; no conclusion about compatibility or redistribution."
    elif low.startswith("community/toom/"):
        ids=["TOOM_README","NO_ARCHIVE_COMMIT"]; cls="no_known_license_unclear_lineage"; status="unreviewed_rights"; notes="Described as DOOM source port; no license in supplied subtree; source-level lineage and relevant Doom licensing need mapping."
    elif low.startswith("community/holyirc/") or low.startswith("community/satania-buddy/"):
        ids=["UPSTREAM_EXODUS_COMMUNITY","NO_ARCHIVE_COMMIT"]; cls="unclear_lineage_no_subtree_license"; status="unreviewed_rights"; notes="No subtree notice in supplied archive; archived EXODUS project describes these Community components under a repository-level Zlib notice, but copy/revision/scope linkage is unproven."
    elif low.startswith("community/cpm/"):
        ids=["CPM_README","CPM_BDSC_PD","NO_ARCHIVE_COMMIT"]; cls="unclear_scope_no_known_license"; status="unreviewed_rights"; notes="BDS C public-domain statement does not expressly cover these two HolyC files."
    elif low.startswith("apps/psalmody/") or low=="src/godbible.hc":
        ids=["TEMPLEOS_CREDITS","NO_ARCHIVE_COMMIT"]; cls="unreviewed_possible_third_party_text_or_music"; status="unreviewed_rights"; notes="Credits identify KJV/Gutenberg material; no per-song/text mapping or independent rights review performed."
    elif low.endswith("/fontstd.hc"):
        ids=["TEMPLEOS_CREDITS","FONT_STD","NO_ARCHIVE_COMMIT"]; cls="public_domain_claim_unverified"; status="unreviewed_rights"; notes="Credits call Std font FreeDOS/PD; provenance and exact grant not independently verified."
    elif low.endswith("/fontcyrillic.hc"):
        ids=["TEMPLEOS_CREDITS","FONT_CYRILLIC","NO_ARCHIVE_COMMIT"]; cls="permission_unclear"; status="unreviewed_rights"; notes="Credits state Cyrillic font was used without permission; this is an unresolved provenance/rights lead, not a legal conclusion."
    elif low in ("src/dskata.hc","src/dskataid.hc","src/kdatatypes.hc"):
        ids=["TEMPLEOS_CREDITS","ATA_SOURCE","NO_ARCHIVE_COMMIT"]; cls="unclear_lineage"; status="unreviewed_rights"; notes="Credits mention ATA register/command material sourced initially from Linux/spec; file-level borrowed material not identified."
    elif low in ("src/amathode.hc","demo/templates/ode1.hc"):
        ids=["TEMPLEOS_CREDITS","ODE_NUMERICAL_RECIPES","NO_ARCHIVE_COMMIT"]; cls="unclear_lineage"; status="unreviewed_rights"; notes="Credits mention Numerical Recipes-derived adaptive RK; no code-level mapping performed."
    elif "mountain" in low or "wolf" in low:
        ids=["TEMPLEOS_CREDITS","PHOTO_ASSETS","NO_ARCHIVE_COMMIT"]; cls="unclear_asset_lineage"; status="unreviewed_rights"; notes="Credits mention public-domain-photo assets and watermarks; exact file/content mapping not proven."
    elif low.startswith("afteregypt/"):
        ids=["TEMPLEOS_CREDITS","NO_ARCHIVE_COMMIT"]; cls="unreviewed_asset_or_code_lineage"; status="unreviewed_rights"; notes="Game subtree may contain embedded art/assets; no per-asset or code-lineage review."
    elif low.startswith("community/"):
        cls="no_known_license"; status="unreviewed_rights"; notes="No applicable subtree license identified in scoped archive."
    # Record only presence of inline license/copyright markers, never their text.
    lowbytes=(raw or b"").lower()
    marker_names=[]
    for marker, label in [(b"spdx-license-identifier", "spdx_identifier"), (b"copyright", "copyright_word"), (b"gnu general public license", "gpl_reference"), (b"public domain", "public_domain_phrase"), (b"license", "license_word")]:
        if marker in lowbytes: marker_names.append(label)
    rows.append({"path":path,"relative_path":rel,"sha256":expected_sha,"bytes":byte_count,"split":split,
      "archive_member_found":raw is not None,"archive_sha256":archive_sha,"archive_hash_matches_manifest":archive_sha==expected_sha,
      "pinned_same_path":pin_path.relative_to(PINNED).as_posix() if pin_path else "","pinned_sha256":pin_sha,
      "pinned_exact_match":pin_status=="exact_sha256_match","pinned_normalized_eol_match":normalized,
      "pinned_comparison":pin_status,"pinned_basename_candidates":basename_rows,"pinned_basename_comparison":basename_status,
      "inline_rights_marker_labels":marker_names,
      "license_evidence_ids":ids,"classification":cls,"status":status,"notes":notes})

counts=collections.Counter(r["classification"] for r in rows)
summary={"dataset_manifest":str(MANIFEST.relative_to(ROOT)),"archive":str(ARCHIVE.relative_to(ROOT)),"archive_sha256":sha(ARCHIVE.read_bytes()),
 "archive_bytes":ARCHIVE.stat().st_size,"manifest_sha256":sha(MANIFEST.read_bytes()),"manifest_files":len(rows),
 "manifest_split_counts":dict(collections.Counter(r["split"] for r in rows)),"manifest_bytes":sum(r["bytes"] for r in rows),
 "archive_hash_matches":sum(r["archive_hash_matches_manifest"] for r in rows),"pinned_source_path":str(PINNED.relative_to(ROOT)),
 "pinned_file_count":sum(1 for p in PINNED.rglob("*") if p.is_file()),"pinned_same_path_count":sum(bool(r["pinned_same_path"]) for r in rows),
 "pinned_exact_hash_count":sum(r["pinned_exact_match"] for r in rows),"pinned_eol_normalized_match_count":sum(r["pinned_normalized_eol_match"] for r in rows),
 "pinned_basename_candidate_count":sum(bool(r["pinned_basename_candidates"]) for r in rows),
 "pinned_basename_exact_match_files":sum(any(c["outcome"]=="exact_sha256_match" for c in r["pinned_basename_candidates"]) for r in rows),
 "pinned_basename_eol_match_files":sum(any(c["outcome"]=="newline_normalized_match" for c in r["pinned_basename_candidates"]) for r in rows),
 "pinned_same_path_different_count":sum(r["pinned_comparison"]=="same_path_different_bytes" for r in rows),
 "pinned_no_same_path_count":sum(r["pinned_comparison"]=="no_same_path_candidate" for r in rows),
 "classification_counts":dict(counts),"notices":notices,"evidence":evidence}
(OUT/"audit.json").write_text(json.dumps({"summary":summary,"files":rows},indent=2)+"\n",encoding="utf-8")
with (OUT/"audit.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader()
    for r in rows:
        r2=dict(r); r2["license_evidence_ids"]=";".join(r["license_evidence_ids"]); r2["inline_rights_marker_labels"]=";".join(r["inline_rights_marker_labels"]); r2["pinned_basename_candidates"]=";".join(f'{x["pinned_path"]}|{x["sha256"]}|{x["outcome"]}' for x in r["pinned_basename_candidates"]); w.writerow(r2)
print(json.dumps(summary,indent=2))
