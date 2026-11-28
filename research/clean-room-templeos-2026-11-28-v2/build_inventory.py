"""Build a snippet-free inventory from a pinned TempleOS Git object tree."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from urllib.parse import quote
from pathlib import Path

REVISION = "c26482bb6ad3f80106d28504ec5db3c6a360732c"
EXTENSIONS = {".hc", ".hh", ".dd"}

# These are evidence leads from the creator-attributed Credits.DD, not
# legal determinations. A path association can be direct, textual, or only
# a bounded keyword lead; each record says which.
CREDIT_MAP: dict[str, dict[str, str]] = {
    "Kernel/FontStd.HC": {"evidence": "credits_freedos_standard_font", "association": "direct_path", "status": "public_domain_material_claimed", "decision": "hold_for_provenance_review"},
    "Kernel/FontCyrillic.HC": {"evidence": "credits_orientdisplay_cyrillic_font", "association": "direct_path", "status": "third_party_permission_unclear", "decision": "exclude_pending_resolution"},
    "Kernel/Mem/MAllocFree.HC": {"evidence": "credits_ticketmaster_heap_algorithm", "association": "direct_path", "status": "third_party_adaptation_unclear", "decision": "exclude_pending_lineage_review"},
    "Kernel/Compress.HC": {"evidence": "credits_magazine_lzw_algorithm", "association": "direct_path", "status": "third_party_source_unclear", "decision": "exclude_pending_lineage_review"},
    "Adam/AMathODE.HC": {"evidence": "credits_numerical_recipes_ode_algorithm", "association": "direct_path", "status": "third_party_adaptation_unclear", "decision": "exclude_pending_lineage_review"},
    "Misc/PCIDevices.DD": {"evidence": "credits_included_pci_device_list", "association": "direct_path", "status": "third_party_data_terms_unclear", "decision": "exclude_pending_provenance_review"},
    "Demo/ToHtmlToTXTDemo/ToHtml.HC": {"evidence": "credits_unknown_html_contributor", "association": "direct_path", "status": "contributor_terms_unclear", "decision": "exclude_pending_license_review"},
    "Kernel/KMathB.HC": {"evidence": "credits_knuth_lcg_source", "association": "content_lead_confirmed_by_in_file_credits_reference", "status": "third_party_algorithm_lead_unresolved", "decision": "exclude_pending_lineage_review"},
}

ATA_RE = re.compile(r"(?:^|/)Kernel/BlkDev/[^/]*ATA[^/]*\.HC$", re.I)
TEXT_DATA_RE = re.compile(r"(?:Bible|KJV|KingJames|Webster|Psalm|Hymn|Song|Lyrics|Quote|Scripture)", re.I)
LICENSE_PATTERNS: dict[str, re.Pattern[bytes]] = {
    "explicit_license_phrase": re.compile(rb"\blicen[cs]e\s*[:=]|\blicen[cs]ed\s+under\b|\blicen[cs]e\s+terms\b", re.I),
    "copyright_notice_shape": re.compile(rb"\bcopyright\s*(?:\(c\)\s*)?(?:19|20)\d{2}|\(c\)\s*(?:19|20)\d{2}|\xa9\s*(?:19|20)\d{2}", re.I),
    "public_domain_phrase": re.compile(rb"public[ -]domain", re.I),
    "permission_phrase": re.compile(rb"\bpermission\b|\ball rights reserved\b", re.I),
    "copyleft_family": re.compile(rb"\b(?:GPL|LGPL|AGPL|MPL|EPL|CDDL)\b", re.I),
    "permissive_family": re.compile(rb"\b(?:BSD|MIT|Apache|Zlib|ISC|CC0|Creative Commons)\b", re.I),
}
ATTRIBUTION_PATTERNS: dict[str, re.Pattern[bytes]] = {
    "adapted_from": re.compile(rb"adapted\s+from", re.I),
    "taken_from": re.compile(rb"taken\s+from", re.I),
    "ported_from": re.compile(rb"ported\s+from", re.I),
    "derived_from": re.compile(rb"derived\s+from", re.I),
    "based_on": re.compile(rb"based\s+on", re.I),
    "credits_reference": re.compile(rb"Credits\.DD|/Doc/Credits", re.I),
    "attributed_to_or_thanks": re.compile(rb"\b(?:attributed\s+to|credited\s+to|thanks\s+to|written\s+by)\b", re.I),
}


def git(repo: Path, *args: str, input_bytes: bytes | None = None) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args], input=input_bytes)


def read_tree_blobs(repo: Path) -> list[tuple[str, str, bytes]]:
    raw = git(repo, "ls-tree", "-r", "-z", "--format=%(objectname)%x09%(path)", REVISION)
    rows: list[tuple[str, str]] = []
    for item in raw.split(b"\0"):
        if not item:
            continue
        oid, path = item.split(b"\t", 1)
        path_text = path.decode("utf-8", "surrogateescape")
        if Path(path_text).suffix.lower() in EXTENSIONS:
            rows.append((oid.decode("ascii"), path_text))
    requested = b"".join(oid.encode("ascii") + b"\n" for oid, _ in rows)
    output = git(repo, "cat-file", "--batch", input_bytes=requested)
    pos = 0
    results: list[tuple[str, str, bytes]] = []
    for oid, path in rows:
        end = output.index(b"\n", pos)
        header = output[pos:end].split()
        if header[0].decode("ascii") != oid or header[1] != b"blob":
            raise RuntimeError(f"unexpected cat-file response for {path}")
        size = int(header[2])
        pos = end + 1
        blob = output[pos : pos + size]
        if len(blob) != size or output[pos + size : pos + size + 1] != b"\n":
            raise RuntimeError(f"truncated cat-file response for {path}")
        results.append((oid, path, blob))
        pos += size + 1
    return results


def marker_scan(data: bytes) -> tuple[dict[str, list[int]], dict[str, list[int]]]:
    license_hits: dict[str, list[int]] = {}
    attribution_hits: dict[str, list[int]] = {}
    for line_no, line in enumerate(data.splitlines(), 1):
        for label, pattern in LICENSE_PATTERNS.items():
            if pattern.search(line):
                license_hits.setdefault(label, []).append(line_no)
        for label, pattern in ATTRIBUTION_PATTERNS.items():
            if pattern.search(line):
                attribution_hits.setdefault(label, []).append(line_no)
    return license_hits, attribution_hits


def classify(path: str, license_hits: dict[str, list[int]], attribution_hits: dict[str, list[int]]) -> dict:
    ext = Path(path).suffix.lower()
    review_priority = "normal"
    if path.startswith("Compiler/") or path.startswith("Adam/DolDoc/") or path in {"Doc/HolyC.DD", "Doc/DolDoc.DD", "Doc/DolDocOverview.DD"}:
        review_priority = "high_language_or_doldoc_value"
    elif path.startswith("Kernel/"):
        review_priority = "high_core_runtime_value"
    content_role = "HolyC_or_header_source" if ext in {".hc", ".hh"} else "DolDoc_or_documentation"
    mapped = CREDIT_MAP.get(path)
    if mapped:
        evidence = mapped["evidence"]
        status = mapped["status"]
        decision = mapped["decision"]
        association = mapped["association"]
    elif ATA_RE.search(path):
        evidence = "credits_linux_then_spec_ata_definitions"
        status = "possible_third_party_lineage_unresolved"
        decision = "hold_for_target_mapping_review"
        association = "filename_keyword_lead_only"
    elif (ext == ".dd" and TEXT_DATA_RE.search(path)) or path.startswith("Apps/Psalmody/"):
        evidence = "credits_project_gutenberg_text_or_music_lead"
        status = "possible_third_party_text_or_music_unresolved"
        decision = "hold_for_text_source_review"
        association = "filename_keyword_lead_only"
    elif license_hits or attribution_hits:
        evidence = "inline_notice_or_attribution_marker_scan"
        status = "lexical_rights_or_attribution_marker_review_required"
        decision = "hold_for_manual_notice_or_lineage_review"
        association = "marker_presence_only"
    else:
        evidence = "no_specific_credit_or_notice_match_in_bounded_screen"
        status = "creator_pd_claim_provisional_file_lineage_unverified"
        decision = "provisional_review_candidate_not_cleared"
        association = "no_exception_mapped"

    return {
        "credits_mapping": evidence,
        "credits_association_type": association,
        "rights_status": status,
        "candidate_status": decision,
        "suggested_review_priority": review_priority,
        "content_role": content_role,
        "creator_public_domain_claim_relevant": True,
        "creator_public_domain_claim_verified_per_file": False,
        "marker_scan_semantic_review_performed": False,
        "permissive_license_evidenced_for_file": False,
        "copyleft_license_evidenced_for_file": False,
        "teri_authored": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True, help="TempleOS source Git worktree; any sparse checkout is okay")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    repo = args.repo.resolve()
    head = git(repo, "rev-parse", REVISION).decode().strip()
    if head != REVISION:
        raise RuntimeError(f"revision mismatch: {head}")

    rows = []
    for oid, path, blob in read_tree_blobs(repo):
        license_hits, attribution_hits = marker_scan(blob)
        rights = classify(path, license_hits, attribution_hits)
        if path == "Doc/Credits.DD":
            rights.update({
                "rights_status": "creator_authored_credits_document_public_domain_claim",
                "candidate_status": "primary_evidence_document_not_training_corpus_candidate",
                "credits_mapping": "primary_rights_and_exception_evidence",
                "credits_association_type": "document_self",
            })
        rows.append({
            "path": path,
            "source_url": f"https://raw.githubusercontent.com/cia-foundation/TempleOS/{REVISION}/{quote(path, safe='/')}",
            "extension": Path(path).suffix.lower(),
            "bytes": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest(),
            "git_blob_oid": oid,
            "inline_license_notice_markers": license_hits,
            "inline_attribution_markers": attribution_hits,
            **rights,
        })

    rows.sort(key=lambda row: row["path"].casefold())
    counts: dict[str, int] = {}
    for row in rows:
        ext = row["extension"]
        counts[ext] = counts.get(ext, 0) + 1
    manifest = {
        "schema_version": 1,
        "audit_id": "clean-room-templeos-2026-11-28-v2",
        "workspace": "TERI repository root; machine-local path omitted",
        "source": {
            "repository": "https://github.com/cia-foundation/TempleOS",
            "revision": REVISION,
            "tag": "final",
            "worktree": "local pinned TempleOS checkout; not included",
            "worktree_sparse": True,
            "git_tree_path_count": int(git(repo, "ls-tree", "-r", "--name-only", REVISION).count(b"\n")),
            "inventory_file_count": len(rows),
            "extension_counts": counts,
            "root_license_file_present": bool(git(repo, "ls-tree", REVISION, "LICENSE").strip()),
        },
        "rights_evidence": [
            {"id": "site_pd_claim", "url": "https://www.templeos.org/", "type": "project_site_public_domain_statement", "authority_limit": "Site identifies trapexit as maintainer; estate authority not authenticated."},
            {"id": "credits", "url": f"https://raw.githubusercontent.com/cia-foundation/TempleOS/{REVISION}/Doc/Credits.DD", "type": "creator_attributed_document_claiming_public_domain_and_listing_exceptions", "sha256": next(r["sha256"] for r in rows if r["path"] == "Doc/Credits.DD")},
            {"id": "pinned_tree", "url": f"https://github.com/cia-foundation/TempleOS/tree/{REVISION}", "type": "source_provenance_snapshot", "authority_limit": "Mirror provenance does not authenticate a rights grant."},
        ],
        "credits_exception_register": [
            {"id": "freedos_standard_font", "source_paths": ["Kernel/FontStd.HC"], "evidence_id": "credits", "classification": "public_domain_material_claimed", "mapping": "explicit_path", "limitation": "Credits claim public-domain status; independent source/revision not reviewed."},
            {"id": "orientdisplay_cyrillic_font", "source_paths": ["Kernel/FontCyrillic.HC"], "evidence_id": "credits", "classification": "third_party_permission_unclear", "mapping": "explicit_path", "limitation": "Credits state included without permission; no independent permission inquiry."},
            {"id": "linux_then_spec_ata_definitions", "source_paths": ["Kernel/BlkDev/DskATA.HC", "Kernel/BlkDev/DskATAId.HC"], "evidence_id": "credits", "classification": "possible_third_party_lineage_unresolved", "mapping": "filename_keyword_lead_only", "limitation": "Credits do not identify exact affected files or code boundaries; filename matches are not derivation evidence."},
            {"id": "ticketmaster_heap_algorithm", "source_paths": ["Kernel/Mem/MAllocFree.HC"], "evidence_id": "credits", "classification": "third_party_adaptation_unclear", "mapping": "explicit_path", "limitation": "Adaptation extent and terms unspecified."},
            {"id": "magazine_lzw_algorithm", "source_paths": ["Kernel/Compress.HC"], "evidence_id": "credits", "classification": "third_party_source_unclear", "mapping": "explicit_path", "limitation": "Magazine/source identity, adaptation extent, and terms unspecified."},
            {"id": "numerical_recipes_ode", "source_paths": ["Adam/AMathODE.HC"], "evidence_id": "credits", "classification": "third_party_adaptation_unclear", "mapping": "explicit_path", "limitation": "Exact source/implementation boundary and terms were not reviewed."},
            {"id": "public_domain_photos_game_images", "source_paths": [], "evidence_id": "credits", "classification": "third_party_asset_source_claim_unverified", "mapping": "no_complete_path_mapping", "limitation": "Credits name a game mountain and BlackDiamond wolf; asset files/boundaries were not inventoried as HC/HH/DD."},
            {"id": "fat32_microsoft_ownership_statement", "source_paths": ["Kernel/BlkDev/FileSysFAT.HC"], "evidence_id": "credits", "classification": "third_party_specification_reference", "mapping": "topic_keyword_lead_only", "limitation": "Ownership statement does not itself establish a source-code license or copied implementation."},
            {"id": "pci_device_list", "source_paths": ["Misc/PCIDevices.DD"], "evidence_id": "credits", "classification": "third_party_data_terms_unclear", "mapping": "explicit_path", "limitation": "Data source and terms unresolved."},
            {"id": "unknown_html_contributor", "source_paths": ["Demo/ToHtmlToTXTDemo/ToHtml.HC"], "evidence_id": "credits", "classification": "contributor_terms_unclear", "mapping": "explicit_path", "limitation": "Contributor and terms not identified."},
            {"id": "borland_speaker_and_ps2_vga_references", "source_paths": [], "evidence_id": "credits", "classification": "possible_third_party_reference_unresolved", "mapping": "no_complete_path_mapping", "limitation": "Credits describe origin/reference but do not provide exact file boundaries."},
            {"id": "project_gutenberg_dictionary_bible", "source_paths": ["Apps/Psalmody/"], "evidence_id": "credits", "classification": "possible_third_party_text_or_music_unresolved", "mapping": "directory_level_review_lead", "limitation": "Exact embedded text/music and file mapping remain unreviewed."},
            {"id": "cody_rigby_pixel_art", "source_paths": [], "evidence_id": "credits", "classification": "commissioned_third_party_art_terms_unresolved", "mapping": "no_complete_path_mapping", "limitation": "Credits note payment but do not state rights-transfer terms; artwork is outside the three inventoried extensions."},
            {"id": "erik_van_der_karbargenbok_download_scripts", "source_paths": [], "evidence_id": "credits", "classification": "separate_contributor_no_license_identified", "mapping": "no_complete_path_mapping", "limitation": "Credits identify author for shell scripts; scope/license not reviewed and most scripts are outside extensions."},
            {"id": "knuth_lcg", "source_paths": ["Kernel/KMathB.HC"], "evidence_id": "credits", "classification": "third_party_algorithm_lead_unresolved", "mapping": "in_file_credits_reference", "limitation": "Exact derivation/scope not established; no license status inferred."},
            {"id": "matlab_osdev_and_other_inspiration", "source_paths": [], "evidence_id": "credits", "classification": "inspiration_or_reference_not_code_derivation_finding", "mapping": "no_complete_path_mapping", "limitation": "Credits mention inspiration and tips; no specific copied code path identified."}
        ],
        "classification_limits": [
            "The broad TempleOS creator/site public-domain claim is recorded as provisional evidence, not a per-file determination.",
            "Marker scan records only marker labels and line numbers; it does not establish the legal scope or accuracy of a notice.",
            "All lexical matches require manual context review; words such as 'credits', 'author', 'copyright', or a license name may occur in ordinary discussion.",
            "No file is rights-cleared solely because no exception or notice marker was detected.",
            "The source inventory is limited to .HC, .HH, and .DD blobs at the pinned revision; assets, binaries, other data types, history, and embedded material are not exhaustively classified.",
            "All source snippets are omitted. This is not legal advice or a use-specific rights opinion.",
            "Aiwnios/TERRY and TERI-authored material are outside this manifest; Aiwnios root BSD is not applied to this inventory.",
        ],
        "files": rows,
    }
    (args.out / "source_inventory.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = ["path", "source_url", "extension", "bytes", "sha256", "git_blob_oid", "rights_status", "candidate_status", "suggested_review_priority", "credits_mapping", "credits_association_type", "inline_license_notice_markers", "inline_attribution_markers"]
    with (args.out / "source_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            outrow = {key: row.get(key) for key in fields}
            for key in ("inline_license_notice_markers", "inline_attribution_markers"):
                outrow[key] = json.dumps(outrow[key], separators=(",", ":"), ensure_ascii=False)
            writer.writerow(outrow)
    print(json.dumps({"revision": REVISION, "inventory_files": len(rows), "extension_counts": counts}, sort_keys=True))


if __name__ == "__main__":
    main()
