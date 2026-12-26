"""Local, append-only snapshots of user-entered usable machine limits in mm."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from secrets import token_hex

from . import manufacturing


_SCHEMA = "PEAR-machine-1"
_LIMITS = ("limit_u", "limit_v", "limit_diameter", "limit_length", "limit_tool_diameter", "limit_reach")
_LINK = re.compile(r"(?i)://|\b(?:file:|mailto:|www\.)")


def _scope(site, process, axis):
    if (site not in ("mechspace", "roberts") or process not in ("mill", "turn", "turn_mill")
            or axis not in ("X", "Y", "Z")):
        raise ValueError("Choose a UCL workshop, machining route and setup axis.")
    return dict(schema=_SCHEMA, site=site, process=process, axis=axis)


def _values(setup, process):
    """Only these eight fields can cross from one job to another."""
    if not isinstance(setup, dict):
        raise ValueError("Invalid machine setup.")
    values = {key: setup.get(key, "") for key in ("machine", "evidence", *_LIMITS)}
    if not all(isinstance(v, str) and v.isprintable() and len(v) <= 80 for v in values.values()):
        raise ValueError("Use plain text of up to 80 characters per field.")
    for key in ("machine", "evidence"):
        if not values[key].strip() or _LINK.search(values[key]):
            raise ValueError("Enter the machine and a source or date in plain text, without links.")
    required = {"limit_length"}
    if process != "turn":
        required.update(("limit_u", "limit_v"))
    if process != "mill":
        required.add("limit_diameter")
    for key in _LIMITS:
        label = manufacturing._LABELS[key]
        if manufacturing._number(values[key], label) is None and key in required:
            raise ValueError(f"Enter the usable {label} in mm before saving.")
    return values


def save(root: Path, site: str, process: str, axis: str, setup: dict) -> str:
    """Write a new version only on request. Never overwrite an earlier estimate."""
    record = _scope(site, process, axis)
    record.update(values=_values(setup, process), saved_utc=datetime.now(timezone.utc).isoformat(),
                  version=token_hex(8))
    data = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    key = sha256(data).hexdigest()
    folder = root/"machine-setups"
    if folder.is_symlink() or folder.is_junction():
        raise ValueError("Choose a local machine setup directory without links.")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/(key + ".json")
    with path.open("xb") as out:
        out.write(data)
    return key


def options(root: Path, site: str, process: str, axis: str) -> list[dict]:
    """Read matching versions newest first. A damaged entry cannot hide other setups."""
    if site == "manual":
        return []
    scope = _scope(site, process, axis)
    folder = root/"machine-setups"
    if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
        return []
    rows = []
    for path in folder.glob("*.json"):
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 8192:
                continue
            data = path.read_bytes()
            if sha256(data).hexdigest() != path.stem:
                continue
            record = json.loads(data)
            if (not isinstance(record, dict) or record.keys() != scope.keys() | {"saved_utc", "values", "version"}
                    or not re.fullmatch("[0-9a-f]{16}", record["version"])
                    or any(record[k] != v for k, v in scope.items())):
                continue
            date = datetime.fromisoformat(record["saved_utc"])
            values = _values(record["values"], process)
            if date.tzinfo != timezone.utc or values != record["values"]:
                continue
        except (OSError, ValueError, TypeError, RecursionError):
            continue
        label = f"{values['machine']} · {date:%d %b %y} · {path.stem[:8]}"
        rows.append((date, dict(id=path.stem, label=label, values=values)))
    return [row for _, row in sorted(rows, key=lambda entry: entry[0], reverse=True)]
