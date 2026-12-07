"""List WHERE two annotators disagree on the shared part (clip c1 + its 3 synthetic images).

`compare` gives the agreement numbers; this lists each disagreement so the adjudicator can open it in CVAT.
Read-only: it only reads two normalize output folders and writes one CSV.

  python scripts/diff_annotators.py --ref work/before --pred work/overlap --out qc/disagreements.csv

Rows (one per disagreement), sorted by clip and frame:
  state     a run of frames where one field differs (e.g. eye: closed vs open, f72-f86)
  event     an event interval present / different in only one of the two
  landmark  a point whose visibility differs or whose position is off by more than the course tolerance
            (visible +-5 px, occluded +-20 px per axis, same as `compare`)
Columns ref_value / pred_value hold what each annotator set; `decision` / `evidence_ref` are left for the adjudicator.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIELDS = ["eye_left", "eye_right", "eye", "mouth", "head", "gaze", "review_reason",
          "eyes_closed_event", "yawn_event", "phone_event"]


def read(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def task_links() -> dict:
    """clip -> state task id, image name -> landmark task id (from this machine's tasks.json, replica 1)."""
    p = REPO / "data" / "manifests" / "tasks.json"
    if not p.exists():
        return {}
    out = {}
    for t in json.loads(p.read_text(encoding="utf-8"))["tasks"]:
        if t.get("replica", 1) != 1:
            continue
        job = t["jobs"][0]["id"] if t.get("jobs") else None
        if t["type"] == "state":
            out[("state", t["clip_id"])] = (t["task_id"], job)
        else:
            for i, f in enumerate(t["files"]):
                out[("img", Path(f).name)] = (t["task_id"], job, i)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", required=True, help="normalize output of annotator 1 (e.g. work/before)")
    ap.add_argument("--pred", required=True, help="normalize output of annotator 2 (e.g. work/overlap)")
    ap.add_argument("--out", default="qc/disagreements.csv")
    ap.add_argument("--host", default="http://localhost:8080")
    a = ap.parse_args(argv)
    ref, pred = Path(a.ref), Path(a.pred)
    links = task_links()
    rows: list[dict] = []

    def url(kind, key, frame):
        L = links.get((kind, key))
        if not L or not L[1]:
            return ""
        f = frame if kind == "state" else L[2]
        return f"{a.host}/tasks/{L[0]}/jobs/{L[1]}?frame={f}"

    # ---------------------------------------------------------------- states: runs of differing frames per field
    rs = {(r["clip_id"], int(r["task_frame"])): r for r in read(ref / "states.csv")}
    ps = {(r["clip_id"], int(r["task_frame"])): r for r in read(pred / "states.csv")}
    shared = sorted(set(rs) & set(ps))
    for field in FIELDS:
        run = None
        for key in shared + [None]:
            diff = None
            if key is not None:
                a_v, b_v = rs[key].get(field, ""), ps[key].get(field, "")
                diff = (a_v, b_v) if a_v != b_v else None
            if run and (key is None or diff != run["vals"] or key[0] != run["clip"] or key[1] != run["end"] + 1):
                rows.append({"type": "state", "clip_id": run["clip"], "start": run["start"], "end": run["end"],
                             "n_frames": run["end"] - run["start"] + 1, "item": field,
                             "ref_value": run["vals"][0], "pred_value": run["vals"][1],
                             "cvat_ref": url("state", run["clip"], run["start"])})
                run = None
            if diff and run is None:
                run = {"clip": key[0], "start": key[1], "end": key[1], "vals": diff}
            elif diff:
                run["end"] = key[1]

    # ---------------------------------------------------------------- events: intervals not identical in both
    def ev_set(rows_):
        return {(r["clip_id"], r["event"], int(r["start"]), int(r["end"])): r for r in rows_}
    clips = {c for c, _ in shared}
    re_, pe_ = ev_set(r for r in read(ref / "events.csv") if r["clip_id"] in clips), \
        ev_set(r for r in read(pred / "events.csv") if r["clip_id"] in clips)
    for k in sorted(set(re_) ^ set(pe_), key=lambda k: (k[0], k[2])):
        clip, ev, s, e = k
        src = re_.get(k) or pe_[k]
        who_ref = f"{s}-{e} ({e - s + 1}f, {src['status']})" if k in re_ else "-"
        who_pred = f"{s}-{e} ({e - s + 1}f, {src['status']})" if k in pe_ else "-"
        rows.append({"type": "event", "clip_id": clip, "start": s, "end": e, "n_frames": e - s + 1, "item": ev,
                     "ref_value": who_ref, "pred_value": who_pred, "cvat_ref": url("state", clip, s)})

    # ---------------------------------------------------------------- landmarks
    rl = {(r["image_name"], int(r["point_id"])): r for r in read(ref / "landmarks.csv")}
    pl = {(r["image_name"], int(r["point_id"])): r for r in read(pred / "landmarks.csv")}
    for key in sorted(set(rl) & set(pl)):
        r, p = rl[key], pl[key]
        img, pid = key
        if r["visibility"] != p["visibility"]:
            rows.append({"type": "landmark", "clip_id": r["clip_id"], "start": r["source_frame"], "end": r["source_frame"],
                         "n_frames": 1, "item": f"{img} p{pid} ({r['skeleton']}) visibility",
                         "ref_value": f"{r['visibility']}/{r['visibility_reason']}",
                         "pred_value": f"{p['visibility']}/{p['visibility_reason']}", "cvat_ref": url("img", img, 0)})
            continue
        if r["visibility"] == "outside" or not r["x"] or not p["x"]:
            continue
        tol = 5 if r["visibility"] == "visible" else 20
        dx, dy = abs(float(r["x"]) - float(p["x"])), abs(float(r["y"]) - float(p["y"]))
        if dx > tol or dy > tol:
            rows.append({"type": "landmark", "clip_id": r["clip_id"], "start": r["source_frame"], "end": r["source_frame"],
                         "n_frames": 1, "item": f"{img} p{pid} ({r['skeleton']}) position",
                         "ref_value": f"dx={dx:.1f}px", "pred_value": f"dy={dy:.1f}px (tol {tol})",
                         "cvat_ref": url("img", img, 0)})
    for key in sorted(set(rl) ^ set(pl)):
        if key[0] in {k[0] for k in pl} and key[0] in {k[0] for k in rl}:
            rows.append({"type": "landmark", "clip_id": "", "start": "", "end": "", "n_frames": 1,
                         "item": f"{key[0]} p{key[1]} missing", "ref_value": "present" if key in rl else "-",
                         "pred_value": "present" if key in pl else "-", "cvat_ref": url("img", key[0], 0)})

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["type", "clip_id", "start", "end", "n_frames", "item", "ref_value", "pred_value", "cvat_ref",
            "who_is_right", "decision", "evidence_ref"]
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({**r, "who_is_right": "", "decision": "", "evidence_ref": ""})

    print(f"shared: {len(shared)} state frames, {len(set(rl) & set(pl))} landmark points")
    for t in ("state", "event"):
        for r in [r for r in rows if r["type"] == t]:
            print(f"  {t:5s} {r['clip_id']} f{r['start']}-f{r['end']} ({r['n_frames']}f) {r['item']}: "
                  f"ref={r['ref_value']} | pred={r['pred_value']}")
    lm = [r for r in rows if r["type"] == "landmark"]
    by_img: dict[str, int] = {}
    for r in lm:
        by_img[r["item"].split(" ")[0]] = by_img.get(r["item"].split(" ")[0], 0) + 1
    if lm:
        print(f"  landmark: {len(lm)} point(s) differ -> " + ", ".join(f"{k}: {v}" for k, v in by_img.items()))
    print(f"-> {out} ({len(rows)} rows). Fill who_is_right (ref / pred / both_ok / both_wrong), decision, evidence_ref.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
