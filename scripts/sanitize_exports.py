"""Remove CVAT account details (username / email / names) from annotations-only export ZIPs.

CVAT writes the task owner and assignee into <meta> of annotations.xml. Group repos are public, so these values are
blanked before a ZIP is shared or committed (SUBMISSION.md "Kiểm ZIP trước khi chuẩn hóa"). Only the text inside
<username>, <email>, <first_name>, <last_name> (anywhere in the XML) and any text directly inside <owner>/<assignee>
is removed; tags, task names, frames and labels are kept, so normalize/check give the same result.

  python scripts/sanitize_exports.py exports/before                 # clean every ZIP in the folder (backup first)
  python scripts/sanitize_exports.py exports/before exports/after   # several folders
  python scripts/sanitize_exports.py --check submission/exports     # only report; exit 1 if anything is left

The original ZIPs are copied to work/zip_backup/<timestamp>/ (git-ignored) before they are rewritten.
Re-run normalize, check and compare from the cleaned ZIPs afterwards.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIELDS = ("username", "email", "first_name", "last_name")
FIELD_RE = re.compile(r"<(%s)>([^<]*)</\1>" % "|".join(FIELDS))
PERSON_RE = re.compile(r"<(owner|assignee)>([^<]*?)</\1>")  # plain-text owner/assignee (no child tags)


def clean_xml(text: str) -> tuple[str, int]:
    n = 0

    def blank(m: re.Match) -> str:
        nonlocal n
        if m.group(2).strip():
            n += 1
        return f"<{m.group(1)}></{m.group(1)}>"

    text = FIELD_RE.sub(blank, text)
    text = PERSON_RE.sub(blank, text)
    return text, n


def process(zp: Path, check_only: bool, backup_dir: Path | None) -> int:
    with zipfile.ZipFile(zp) as zf:
        entries = [(i, zf.read(i.filename)) for i in zf.infolist()]
    found, new_entries = 0, []
    for info, data in entries:
        if info.filename.lower().endswith(".xml"):
            text, n = clean_xml(data.decode("utf-8"))
            found += n
            data = text.encode("utf-8")
        new_entries.append((info, data))
    if check_only or not found:
        return found
    if backup_dir:
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(zp, backup_dir / zp.name)
    tmp = zp.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as out:
        for info, data in new_entries:
            out.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    tmp.replace(zp)
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folders", nargs="+", help="folders (searched recursively) or single .zip files")
    ap.add_argument("--check", action="store_true", help="report only, change nothing; exit 1 if personal data found")
    ap.add_argument("--no-backup", action="store_true")
    a = ap.parse_args(argv)

    zips: list[Path] = []
    for f in a.folders:
        p = Path(f)
        zips += [p] if p.suffix.lower() == ".zip" else sorted(p.rglob("*.zip"))
    if not zips:
        print("no .zip found in", a.folders)
        return 1
    backup = None if (a.check or a.no_backup) else REPO / "work" / "zip_backup" / datetime.now().strftime("%Y%m%d-%H%M%S")
    total = 0
    for zp in zips:
        n = process(zp, a.check, backup)
        total += n
        if a.check:
            print(f"  {'LEFT ' + str(n) + ' value(s)' if n else 'clean'}  {zp}")
        else:
            print(f"  {'cleaned ' + str(n) + ' value(s)' if n else 'already clean'}  {zp}")
    if a.check:
        print("OK: no account details in the ZIPs" if not total else
              f"FOUND {total} value(s): run without --check to clean them")
        return 1 if total else 0
    if backup and total:
        print(f"originals backed up to {backup.relative_to(REPO)} (git-ignored). Re-run normalize/check from the cleaned ZIPs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
