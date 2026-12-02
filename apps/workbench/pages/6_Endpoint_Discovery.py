"""Local operator-only discovery and analysis page."""
import csv
import io
import json
from collections import Counter
from pathlib import Path

import streamlit as st

from toolbench import epic_endpoints as directory, epic_probe as probe
from toolbench import endpoint_analysis as analysis
from toolbench import epic_collect as bulk
import shlex

st.set_page_config(page_title="Workbench — Endpoint Discovery", page_icon="🌐", layout="wide")
st.title("Endpoint Discovery")
st.caption("Published Epic directory • public FHIR and SMART discovery • offline analysis")
st.info("Advertised capabilities are not proof of configured workflows, clinical access or conformance. Local single-operator use only.")

for folder in (analysis.DIRECTORIES, analysis.OBSERVATIONS):
    folder.mkdir(parents=True, exist_ok=True)

st.subheader("Directory source")
st.code(directory.SOURCE, language=None)
col1, col2 = st.columns(2)
with col1:
    if st.button("Download published Epic directory", type="primary"):
        progress = st.empty()
        try:
            raw_path, csv_path = directory.inventory(analysis.DIRECTORIES, progress=progress.info)
            st.success(f"Saved {csv_path.name}")
            st.session_state["discovery_snapshot"] = str(csv_path)
        except Exception as exc:
            st.error(f"Directory download failed: {exc}. Partial file retained where available.")
with col2:
    upload = st.file_uploader("Import existing directory CSV or Brands JSON", type=["csv", "json"], key="discovery-directory-upload")
    if st.button("Import directory", disabled=upload is None):
        try:
            raw = upload.getvalue()
            if upload.name.lower().endswith(".csv"):
                reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
                if "fhir_base_url" not in (reader.fieldnames or []):
                    raise ValueError("CSV must contain fhir_base_url")
                csv_path = analysis.import_bytes(raw, analysis.DIRECTORIES, "-endpoints.csv")
            else:
                directory.extract(json.loads(raw))
                path = analysis.import_bytes(raw, analysis.DIRECTORIES, "-source-brands.json")
                _, csv_path = directory.inventory(analysis.DIRECTORIES, input_path=path)
            st.session_state["discovery_snapshot"] = str(csv_path)
            st.success(f"Imported {csv_path.name}")
        except Exception as exc:
            st.error(f"Import failed: {exc}")

uploads = st.file_uploader("Import saved probe JSON runs", type=["json"], accept_multiple_files=True, key="discovery-probe-upload")
if st.button("Import probe runs", disabled=not uploads):
    for upload in uploads:
        try:
            raw = upload.getvalue()
            analysis.load_report(raw)
            path = analysis.import_bytes(raw, analysis.OBSERVATIONS, "-probe.json")
            st.success(f"Imported {upload.name} → {path.name}")
        except Exception as exc:
            st.error(f"{upload.name}: {exc}")

snapshots = sorted(analysis.DIRECTORIES.glob("*-endpoints.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
if not snapshots:
    st.info("Download a directory or import the existing endpoint CSV to start.")
    st.stop()
paths = [str(p) for p in snapshots]
if st.session_state.get("discovery_snapshot") not in paths:
    st.session_state["discovery_snapshot"] = paths[0]
snapshot = Path(st.selectbox("Directory snapshot", paths, format_func=lambda p: Path(p).name,
                             key="discovery_snapshot"))
try:
    rows = probe.read_rows(snapshot)
    groups = probe.group_rows(rows)
except Exception as exc:
    st.error(f"Invalid directory snapshot: {exc}")
    st.stop()
directory_hash = analysis.sha256(snapshot.read_bytes())
st.caption(f"Directory SHA-256: {directory_hash}")
reports, errors = analysis.load_reports(bulk.library_paths(analysis.DATA_ROOT))
for error in errors:
    st.warning(error)
index, matching = analysis.index_reports(reports, directory_hash)
index = {base: entries for base, entries in index.items() if base in groups}
stats = analysis.statistics(index)
if len(matching) != len(reports):
    st.caption(f"{len(reports) - len(matching)} report(s) belong to another directory hash; excluded from this view.")
c1, c2, c3 = st.columns(3)
c1.metric("Directory records", len(rows))
c2.metric("Unique HTTPS URLs", len(groups))
c3.metric("Observed URLs", len(index))
st.progress(len(index) / len(groups) if groups else 0)
st.caption(f"{stats.get('observation_sets', 0)} observation sets • {stats.get('requests', 0)} requests • "
           f"{stats.get('http_200', 0)} HTTP 200 • {stats.get('verified', 0)} verified bodies")
if not groups:
    st.warning("No eligible HTTPS endpoint URLs in this snapshot.")
    st.stop()

st.divider()
st.subheader("Collection manager")
st.caption("Read-only collection status. Run or resume in a separate terminal; refresh here to read saved checkpoints.")
full = sum(all(analysis.latest(entries, kind) for kind in bulk.KINDS) for entries in index.values())
attempted = sum(bool(analysis.latest(entries, kind)) for entries in index.values() for kind in bulk.KINDS)
a, b, c = st.columns(3)
a.metric("Both discovery paths recorded", full)
b.metric("Recorded paths", f"{attempted}/{len(groups)*2}")
c.metric("Remaining paths", len(groups)*2-attempted)
st.progress(attempted / (len(groups)*2))
st.button("Refresh library view", key="bulk-refresh")
st.caption("Plan offline, using the selected directory snapshot. Existing matching observations are reused.")
st.code(f"cd {shlex.quote(str(analysis.DATA_ROOT.parents[1]))}\n"
        f"python -m toolbench.epic_collect plan {shlex.quote(str(snapshot))}", language="bash")
folders = []
for manifest_path in sorted((analysis.DATA_ROOT / "collections").glob("*/manifest.json"), reverse=True):
    try:
        manifest = bulk.read_manifest(manifest_path.parent)
        if manifest["source_csv_sha256"] == directory_hash:
            folders.append(manifest_path.parent)
    except (OSError, ValueError, KeyError) as exc:
        st.warning(f"{manifest_path.name}: {exc}")
if folders:
    collection = st.selectbox("Collection", folders, format_func=lambda p: p.name)
    try:
        state = bulk.status(collection)
        st.json(state)
        resolved = state["recorded"] + state["reused"] + state["uncertain"]
        st.progress(resolved / state["total_requests"] if state["total_requests"] else 0)
        st.caption("Uncertain means an interrupted request may have been sent; it will not be repeated automatically.")
        st.code(f"cd {shlex.quote(str(analysis.DATA_ROOT.parents[1]))}\n"
                f"python -m toolbench.epic_collect run {shlex.quote(str(collection))} --confirm-public-discovery", language="bash")
        st.download_button("Export collection manifest", (collection / "manifest.json").read_bytes(),
                           file_name=collection.name + "-manifest.json", mime="application/json")
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Cannot inspect collection: {exc}")
else:
    st.info("No bulk collection planned for this snapshot.")
st.divider()
st.subheader("Endpoint inventory")
inventory = analysis.inventory_rows(groups, index)
query = st.text_input("Search organizations, brands or URLs", key="discovery-search").casefold()
observed_only = st.checkbox("Show observed endpoints only")
filtered = [r for r in inventory if (not observed_only or r["observation_sets"]) and
            (not query or query in json.dumps(groups[r["url"]], ensure_ascii=False).casefold()
             or query in r["url"].casefold())]
st.dataframe(filtered, hide_index=True, use_container_width=True)
labels = {r["url"]: f"{r['organization']} — {r['url']}" for r in inventory}
choices = [r["url"] for r in filtered]
st.subheader("Collect discovery documents")
selected = st.multiselect("Select 1–10 published endpoints", choices, format_func=labels.get,
                          max_selections=10, key="discovery-probe-selection")
confirmed = st.checkbox("I have reviewed the source and applicable usage terms and authorize these public discovery requests.")
st.caption("GET metadata and SMART configuration only; verified TLS, no credentials, no redirects, no retries, sequential requests, stop on 429/503.")
if st.button("Collect selected endpoints", disabled=not selected or not confirmed):
    progress = st.empty()
    try:
        with bulk.collector_lock(analysis.DATA_ROOT):
            result = probe.collect(snapshot, analysis.OBSERVATIONS, selected, progress=progress.info)
        st.session_state["discovery_last_run"] = result.name
        st.rerun()
    except Exception as exc:
        st.error(f"Collection interrupted: {exc}. Completed observations remain on disk.")
if st.session_state.get("discovery_last_run"):
    st.caption("Last run: " + st.session_state["discovery_last_run"])

st.divider()
st.subheader("Endpoint inspection")
if not choices:
    st.info("No endpoints match your filter.")
else:
    selected_url = st.selectbox("Endpoint", choices, format_func=labels.get, key="discovery-inspect")
    st.dataframe(groups[selected_url], hide_index=True, use_container_width=True)
    entries = index.get(selected_url, [])
    if not entries:
        st.info("No observations recorded for this endpoint.")
    else:
        choice = st.selectbox("Observation set", list(range(len(entries))), index=len(entries)-1,
                              format_func=lambda i: f"{entries[i]['started_at']} • {entries[i]['status']} • {entries[i]['file'][:35]}")
        entry = entries[choice]
        metadata = entry["observations"].get("metadata", {})
        smart = entry["observations"].get("smart", {})
        doc = analysis.valid_document(metadata, "metadata")
        smart_doc = analysis.valid_document(smart, "smart")
        overview, fhir, smart_tab, evidence = st.tabs(["Overview", "FHIR", "SMART", "Raw evidence"])
        with overview:
            for kind, obs in entry["observations"].items():
                st.write(f"{kind}: HTTP {obs.get('http_status')} • {obs.get('outcome')} • {analysis.verify(obs)}")
            if doc:
                summary = probe.summarize_metadata(doc)
                st.json({k: v for k, v in summary.items() if k != "resources"})
                st.caption(f"REST signature ({analysis.SIGNATURE_VERSION}): {analysis.signature(doc)}")
        with fhir:
            if doc:
                st.dataframe(analysis.resource_matrix(doc), hide_index=True, use_container_width=True)
                with st.expander("Full CapabilityStatement"):
                    st.json(doc)
            else:
                st.info("No verified CapabilityStatement in this observation set.")
        with smart_tab:
            if smart_doc:
                st.json(smart_doc)
            else:
                st.info("No verified SMART document in this observation set.")
        with evidence:
            for kind, obs in entry["observations"].items():
                st.markdown(f"**{kind} — {analysis.verify(obs)}**")
                st.json({k: v for k, v in obs.items() if k not in ("document", "raw_body", "summary")})
                if isinstance(obs.get("raw_body"), str):
                    with st.expander(f"Original {kind} response"):
                        st.code(obs["raw_body"], language="json")
            observation_name, observation_json = analysis.export_json(
                {**entry, "fhir_base_url": selected_url, "directory_sha256": directory_hash},
                "endpoint-observation")
            st.download_button("Export observation set", observation_json,
                               file_name=observation_name, mime="application/json")

st.divider()
st.subheader("Comparative analysis")
st.caption("Latest recorded request per document type. Only verified successful declarations enter capability comparisons.")
observed = [r for r in inventory if r["observation_sets"]]
signatures = Counter(r["signature"] for r in observed if r["signature"])
releases = Counter(r["release"] for r in observed if r["release"])
c1, c2 = st.columns(2)
c1.metric("REST capability signatures", len(signatures))
c2.metric("Advertised releases", len(releases))
if releases:
    st.dataframe([{"release": k, "endpoints": v} for k, v in releases.items()], hide_index=True)
if signatures:
    st.dataframe([{"signature": k, "endpoints": v} for k, v in signatures.items()], hide_index=True)
st.caption(f"Signature rule: {analysis.SIGNATURE_VERSION}; excludes REST security blocks only. Sample is not a population estimate.")
eligible = [r["url"] for r in observed if r["signature"]]
if len(eligible) >= 2:
    left = st.selectbox("Compare endpoint A", eligible, format_func=labels.get)
    right = st.selectbox("Compare endpoint B", eligible, index=1, format_func=labels.get)
    a = analysis.valid_document(analysis.latest(index[left], "metadata"), "metadata")
    b = analysis.valid_document(analysis.latest(index[right], "metadata"), "metadata")
    st.json(analysis.compare(a, b))
analysis_name, analysis_json = analysis.export_json(
    {"directory_sha256": directory_hash, "signature_version": analysis.SIGNATURE_VERSION,
     "counts": stats, "inventory": inventory, "release_counts": releases,
     "signature_counts": signatures}, "endpoint-analysis")
st.download_button("Export inventory and analysis JSON", analysis_json,
                   file_name=analysis_name, mime="application/json")
original_reports = [(p, r) for p, r in matching if not r.get("collection_id")]
if original_reports:
    report_by_name = {p.name: p for p, r in original_reports}
    report_name = st.selectbox("Saved probe run", list(report_by_name))
    st.download_button("Export original probe JSON", report_by_name[report_name].read_bytes(),
                       file_name=report_name, mime="application/json")
