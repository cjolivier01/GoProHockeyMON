#!/usr/bin/env python3
"""Generate CAD-style configuration drawings for the HockeyMON Small camera case.

The script reads scalar defaults from ``hockeymon_small_camera_case_blender.py``
without importing Blender, so the labels track the current generator.  The
drawings are explanatory, not manufacturing drawings; geometry is schematic
and explicitly marked NTS (not to scale).

Run with a Python that has matplotlib, for example::

    python generate_hockeymon_small_camera_case_dimension_pdf.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import math
import re
import tempfile
import textwrap
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge


# Preserve the invocation path instead of resolving a workspace symlink.  This
# keeps the generated PDF beside the script name the user actually ran (for
# example, in the Blender project directory) while still reading the colocated
# current generator through that same workspace view.
HERE = Path(__file__).absolute().parent
MODEL_SOURCE = HERE / "hockeymon_small_camera_case_blender.py"
CAMERA_SOURCE = HERE.parent / "mission1-dummy" / "gopro_mission1_dummy_blender.py"
FAN_PRESET_SOURCE = HERE.parent / "common" / "fan_size_presets.py"
OUTPUT_PDF = HERE / "hockeymon_small_camera_case_configuration_dimensions.pdf"
TOTAL_SHEETS = 0
UNDERSIZED_NOTE_BOXES: list[tuple[str, float]] = []

# Matplotlib warns when an equal-aspect schematic asks it to preserve both a
# fixed view window and a fixed panel rectangle.  It safely expands the view;
# suppress the otherwise noisy, repeated diagnostic during batch generation.
warnings.filterwarnings("ignore", message="Ignoring fixed .* limits.*")

INK = "#152536"
BLUE = "#1668a8"
CYAN = "#2f91b8"
ORANGE = "#db6b28"
GREEN = "#39865b"
RED = "#b34848"
PURPLE = "#7657a8"
GRAY = "#607181"
LIGHT = "#eef3f6"
GRID = "#dce5ea"
WHITE = "#ffffff"


def _safe_value(node: ast.AST, env: dict[str, object]):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Attribute):
        owner = _safe_value(node.value, env)
        if isinstance(owner, dict):
            return owner[node.attr]
        raise ValueError
    if isinstance(node, ast.Tuple):
        return tuple(_safe_value(item, env) for item in node.elts)
    if isinstance(node, ast.List):
        return [_safe_value(item, env) for item in node.elts]
    if isinstance(node, ast.UnaryOp):
        value = _safe_value(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -value
        if isinstance(node.op, ast.UAdd):
            return +value
    if isinstance(node, ast.BinOp):
        left = _safe_value(node.left, env)
        right = _safe_value(node.right, env)
        operators = {
            ast.Add: lambda a, b: a + b,
            ast.Sub: lambda a, b: a - b,
            ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b,
        }
        for operator_type, operation in operators.items():
            if isinstance(node.op, operator_type):
                return operation(left, right)
    raise ValueError


def _assignment_target_names(target: ast.AST) -> tuple[str, ...]:
    """Return every simple name bound by an assignment target."""
    if isinstance(target, ast.Name):
        return (target.id,)
    if isinstance(target, (ast.Tuple, ast.List)):
        return tuple(
            name
            for element in target.elts
            for name in _assignment_target_names(element)
        )
    if isinstance(target, ast.Starred):
        return _assignment_target_names(target.value)
    return ()


def _supported_top_level_assignments(
    tree: ast.Module,
    path: Path,
) -> tuple[tuple[str, ast.AST, int], ...]:
    """Find parseable assignments and reject uppercase targets we could omit.

    A single-name regular or annotated assignment is deterministic enough for
    the static evaluator.  Chained, unpacked, augmented, or otherwise complex
    uppercase assignments deliberately fail here instead of silently falling
    out of the generated dimension inventory.
    """
    supported = []
    unsupported: dict[str, int] = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign):
            if len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
                supported.append((statement.targets[0].id, statement.value, statement.lineno))
                continue
            targets = statement.targets
        elif isinstance(statement, ast.AnnAssign):
            if isinstance(statement.target, ast.Name) and statement.value is not None:
                supported.append((statement.target.id, statement.value, statement.lineno))
                continue
            targets = (statement.target,)
        elif isinstance(statement, ast.AugAssign):
            targets = (statement.target,)
        else:
            continue

        for target in targets:
            for name in _assignment_target_names(target):
                if name.isupper():
                    unsupported[name] = statement.lineno

    if unsupported:
        details = ", ".join(
            f"{name} (line {line})" for name, line in sorted(unsupported.items())
        )
        raise RuntimeError(
            f"Unsupported top-level uppercase assignment form in {path}: {details}. "
            "Use one simple-name assignment per configuration variable so the "
            "dimension PDF cannot silently omit it."
        )
    return tuple(supported)


def read_assignments(
    path: Path,
    external_values: dict[str, object] | None = None,
) -> tuple[dict[str, object], dict[str, int], dict[str, int]]:
    """Read safe top-level assignments and report every unsupported expression."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result: dict[str, object] = {}
    evaluation_env = dict(external_values or {})
    unresolved: dict[str, int] = {}
    lines: dict[str, int] = {}
    for name, expression, line in _supported_top_level_assignments(tree, path):
        lines[name] = line
        try:
            value = _safe_value(expression, evaluation_env)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            unresolved[name] = line
            continue
        result[name] = value
        evaluation_env[name] = value
    return result, unresolved, lines


M, CAMERA_UNRESOLVED_ASSIGNMENTS, CAMERA_ASSIGNMENT_LINES = read_assignments(CAMERA_SOURCE)
C, MODEL_UNRESOLVED_ASSIGNMENTS, MODEL_ASSIGNMENT_LINES = read_assignments(
    MODEL_SOURCE,
    external_values={"mission1": M},
)

# These values are derived by runtime helper calls rather than being direct
# user-editable dimensions.  Every other unsupported uppercase assignment is
# treated as a parser coverage regression and aborts generation.
EXPLICIT_UNRESOLVED_CONFIG = {
    "MISSION1_REAR_MIC_LOCAL_CENTER": "derived runtime microphone datum",
    "CAMERA_REAR_MIC_LOCAL_CENTERS": "derived runtime microphone datums",
}
UNEXPECTED_UNRESOLVED_CONFIG = {
    name: line
    for name, line in {
        **CAMERA_UNRESOLVED_ASSIGNMENTS,
        **MODEL_UNRESOLVED_ASSIGNMENTS,
    }.items()
    if name.isupper() and name not in EXPLICIT_UNRESOLVED_CONFIG
}
if UNEXPECTED_UNRESOLVED_CONFIG:
    raise RuntimeError(
        "Unsupported uppercase configuration assignments require safe parsing "
        f"or explicit classification: {UNEXPECTED_UNRESOLVED_CONFIG}"
    )

@dataclass(frozen=True)
class FeatureRule:
    key: str
    title: str
    description: str
    patterns: tuple[str, ...]


@dataclass(frozen=True)
class DimensionEntry:
    identity: str
    name: str
    raw_name: str
    source: str
    source_file: str
    source_line: int
    value: object
    kind: str
    feature_key: str


@dataclass(frozen=True)
class FeatureSection:
    key: str
    title: str
    description: str
    entries: tuple[DimensionEntry, ...]
    first_page: int
    last_page: int


@dataclass(frozen=True)
class DocumentSection:
    title: str
    description: str
    first_page: int
    last_page: int


FEATURE_RULES = (
    FeatureRule(
        "rear_cables",
        "External power and compact rear wall",
        "Two lid-captured entries, reusable screw clamps, jacket clearance and rear enclosure cutoff.",
        (r"^REAR_CABLE_", r"^COMPACT_REAR_WALL_"),
    ),
    FeatureRule(
        "rear_battery",
        "Internal rear battery bay",
        "Flat battery fit, USB clearance, low end stops, rounded rear corners and two-screw retaining bar.",
        (r"^REAR_BATTERY_",),
    ),
    FeatureRule(
        "mission1",
        "GoPro MISSION 1 reference geometry",
        "Camera body, reference envelope, lens, controls, ports and microphone datums.",
        (r"^MISSION1\.",),
    ),
    FeatureRule(
        "rear_taper",
        "Rear shell taper and protected envelope",
        "Rear width/height taper, screw islands and protected hardware envelope dimensions.",
        (r"^REAR_(?:WIDTH|HEIGHT|TAPER)",),
    ),
    FeatureRule(
        "eye",
        "Eye openings, eyelids and lid closure",
        "Direct eye mouths, open-top loading slots, eyelid lands and lid-completed openings.",
        (r"^(?:EYE|EYELID)_",),
    ),
    FeatureRule(
        "front_stops",
        "Camera front stops and shell-rooted datums",
        "Lower lens-forward datums, upper anti-tilt contacts, gussets and shell roots.",
        (r"^CAMERA_FRONT_STOP_",),
    ),
    FeatureRule(
        "brackets",
        "Camera brackets and hold-down hardware",
        "Monolithic removable brackets, side locators, M3 bosses and preload interfaces.",
        (r"^CAMERA_(?:BRACKET|HOLD_DOWN)_",),
    ),
    FeatureRule(
        "cradle_cooling",
        "Camera cradle, support, cooling and access",
        "Fixed guides, support pads, under-camera airflow, USB access and microphone clearances.",
        (
            r"^CAMERA_(?:CRADLE|SUPPORT|FLOOR|MIN_FLOOR|COOLING|USB|MIC|REAR_MIC)_",
            r"^USB_",
        ),
    ),
    FeatureRule(
        "lid_fasteners",
        "Lid, front anchor and material-aware fasteners",
        "Main lid stack, locating lip, hidden nose-first anchor, screw sinks, rigid heat inserts and TPU self-tapping pilots.",
        (
            r"^LID_(?!FAN_)",
            r"^CASE_BODY_",
            r"^(?:FASTENER|HEAT_INSERT|M3)_",
            r"^MANUAL_FASTENER_",
        ),
    ),
    FeatureRule(
        "carrier",
        "Rotating cartridge and carrier",
        "Pivot stack, thrust interface, tray, guide, service path and removable front stop.",
        (r"^CAMERA_(?:CARRIER|CARTRIDGE)_", r"^ADJUSTABLE_"),
    ),
    FeatureRule(
        "worm",
        "Worm, horizontal shaft and split journals",
        "Purchased worm reference, shaft support, plain bushings, wall passage and removable caps.",
        (r"^CAMERA_WORM_",),
    ),
    FeatureRule(
        "idler",
        "Purchased worm wheel and vertical idler stack",
        "Purchased wheel, vertical shaft, lower journal, upper cap and retention hardware.",
        (r"^CAMERA_IDLER_",),
    ),
    FeatureRule(
        "gear_mesh",
        "Gear mesh and sector engagement",
        "Gear module, backlash, pitch-center clearances and radial engagement controls.",
        (r"^CAMERA_GEAR_",),
    ),
    FeatureRule(
        "acoustic",
        "Fan acoustic cassette and baffles",
        "Open trough, removable lid, boot seals, baffles, flow throats and service hardware.",
        (r"^FAN_ACOUSTIC_",),
    ),
    FeatureRule(
        "rear_fans",
        "Rear-wall and lid fans, cover, cable route and gaskets",
        "Selectable fan stations, mounting seats, openings, screw patterns, optional screw-locked domed cover, post-safe cable-only exit/hood and compliant gaskets.",
        (r"^(?:REAR|LID)_FAN_", r"^FAN_GASKET_"),
    ),
    FeatureRule(
        "bottom_mount",
        "Angled bottom captive-nut mount",
        "Forward tilt, flush post seat, through-hole, press-fit nut pocket, snap lips, boss wall and placement search dimensions.",
        (r"^BOTTOM_MOUNT_",),
    ),
    FeatureRule(
        "keystone",
        "Bottom keystone snap sockets",
        "Complete native housing, cartridge envelope, locating rails, snap ramps and fit clearances.",
        (r"^BOTTOM_KEYSTONE_",),
    ),
    FeatureRule(
        "shell",
        "Main shell, floor, visor and loft",
        "Rounded-triangular envelope, wall/floor construction, loft stations and visor geometry.",
        (r"^(?:BODY_|BASE_|BOTTOM_THICKNESS(?:_|$)|FOOTPRINT_|VISOR_)",),
    ),
    FeatureRule(
        "camera_layout",
        "Camera layout, optics and installation",
        "Camera axes, forward placement, lens outset, body envelopes and installation sweeps.",
        (r"^CAMERA_",),
    ),
    FeatureRule(
        "assembly",
        "Assembly preview and service motion",
        "Exploded-preview offsets, lid lift and service-sweep dimensional controls.",
        (r"^(?:ASSEMBLY|PREVIEW)_",),
    ),
    FeatureRule(
        "manufacturing",
        "Boolean, mesh and manufacturing tolerances",
        "Boolean overlap, fragment repair, fit probes and minimum printable lands/webs.",
        (r"^(?:BOOLEAN|FINAL|ROUNDED_CORNER|MIN_|MAX_)", r".*(?:FRAGMENT|MESH_APPROXIMATION).*"),
    ),
    FeatureRule(
        "misc",
        "Other dimensional configuration",
        "Remaining measurable configuration values not owned by a narrower feature group.",
        (r".*",),
    ),
)


NON_DIMENSION_TOKENS = (
    "COLOR", "COMPONENTS", "COSINE", "COUNT", "EDGES", "FACES", "FACTOR",
    "FRACTION", "IMBALANCE", "INDEX", "ITERATIONS", "POINTS",
    "QUOTIENT", "RATIO", "RESOLUTION", "SAMPLES", "SCALE", "SEGMENTS",
    "SIGN", "STARTS", "STEPS", "TEETH", "TRIANGULARITY", "WEIGHT",
)
NON_DIMENSION_TOKEN_RE = re.compile(
    r"(?:^|_)(?:COLOR|COUNT|INDEX|STEPS|TEETH|STARTS|SAMPLES|SEGMENTS|POINTS|"
    r"RESOLUTION|ITERATIONS|QUOTIENT|RATIO|FRACTION|SCALE|FACTOR|WEIGHT|"
    r"COSINE|SIGN|TRIANGULARITY|IMBALANCE|FACES|EDGES|COMPONENTS)(?:_|$)"
)
EXPLICIT_NON_DIMENSIONAL_NUMERIC_NAMES = {
    "CAMERA_WORM_MAX_INPUT_TORQUE_NMM": "non-geometric physical quantity",
    "CAMERA_CARRIER_FINAL_AIRFLOW_GRID": "sampling resolution grid",
    "CAMERA_COOLING_WASH_SAMPLE_GRID": "sampling resolution grid",
    "FAN_ACOUSTIC_FLOW_SECTION_GRID": "sampling resolution grid",
    "FAN_ACOUSTIC_RAY_APERTURE_GRID": "sampling resolution grid",
}
OPTIONAL_DIMENSION_NAMES = {
    "CAMERA_AZIMUTHS_DEG",
    "EYE_CENTER_Z",
    "CAMERA_LENS_OFFSET_Z",
    "CAMERA_ENVELOPE_TANGENTIAL_OFFSET",
    "LID_FAN_AIR_OPENING_DIAMETER_MM",
    "LID_FAN_DEPTH_MM",
    "LID_FAN_HUB_DIAMETER_MM",
    "LID_FAN_MOUNT_SPACING_MM",
    "LID_FAN_CABLE_SLOT_TANGENTIAL_OFFSET",
    "REAR_FAN_CENTER_TANGENTS",
}


def is_numeric_structure(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, (tuple, list)):
        return bool(value) and all(is_numeric_structure(item) for item in value)
    return False


def numeric_exclusion_reason(name: str, value: object) -> str | None:
    if name in OPTIONAL_DIMENSION_NAMES and value is None:
        return None
    if not is_numeric_structure(value):
        return "not a numeric configuration value"
    if name.startswith("_"):
        return "private resolved/runtime state"
    if name in EXPLICIT_NON_DIMENSIONAL_NUMERIC_NAMES:
        return EXPLICIT_NON_DIMENSIONAL_NUMERIC_NAMES[name]
    match = NON_DIMENSION_TOKEN_RE.search(name)
    if match:
        return f"dimensionless/discrete setting ({match.group(0).strip('_')})"
    return None


def infer_dimension_kind(name: str, value: object) -> str:
    if isinstance(value, (tuple, list)):
        if "SECTIONS" in name:
            return "loft/profile coordinates"
        if re.search(r"(?:CENTER|POSITION|TARGET|WAYPOINT|_XY|_XYZ|BOUNDS|_MIN|_MAX)", name):
            return "coordinate position"
        return "multi-axis dimensions"
    if re.search(r"(?:ANGLE|AZIMUTH|SLOPE|_DEG)(?:_|$)", name):
        return "angular dimension"
    if "COUNTERBORE" in name and "DEPTH" in name:
        return "counterbore depth"
    if "COUNTERBORE" in name and "FLOOR" in name:
        return "counterbore floor"
    if "ANNULAR_WEB" in name or ("COUNTERBORE" in name and "WEB" in name):
        return "annular web"
    if re.search(r"(?:DIAMETER|(?:^|_)BORE(?:_|$)|ACROSS_FLATS|(?:^|_)OD(?:_|$)|(?:^|_)ID(?:_|$))", name):
        return "diameter / bore"
    if "RADIUS" in name:
        return "radial dimension"
    if "AREA" in name:
        return "area dimension"
    if "VOLUME" in name:
        return "volume dimension"
    if re.search(r"(?:MODULE|PITCH)", name):
        return "pitch / module"
    if re.search(r"(?:CLEARANCE|GAP|ENDPLAY|BACKLASH|TOLERANCE|INTERFERENCE|OVERLAP|PRELOAD|COMPRESSION)", name):
        return "fit / clearance"
    if re.search(r"(?:THICKNESS|DEPTH|HEIGHT|(?:^|_)Z(?:_|$)|ABOVE|LIFT|FLOOR|LAND|WEB|SKIN)", name):
        return "section / vertical"
    if re.search(r"(?:OFFSET|INSET|MARGIN|TARGET|CENTER|POSITION|RADIAL|TANGENTIAL|OUTSET|PROJECTION|REACH|EXPANSION|RUN|RANGE|STEP|EXTENT|EMBED|BLEND|EXTRA)", name):
        return "offset / position"
    return "linear dimension"


def feature_for_name(name: str) -> str:
    for rule in FEATURE_RULES:
        if any(re.search(pattern, name) for pattern in rule.patterns):
            return rule.key
    raise AssertionError(f"No feature rule for {name}")


def build_dimension_inventory() -> tuple[tuple[DimensionEntry, ...], dict[str, str]]:
    entries = []
    excluded = {}
    sources = (
        ("MODEL", MODEL_SOURCE.name, C, MODEL_ASSIGNMENT_LINES, ""),
        ("MISSION1", CAMERA_SOURCE.name, M, CAMERA_ASSIGNMENT_LINES, "MISSION1."),
    )
    for source, source_file, values, lines, prefix in sources:
        for raw_name, value in values.items():
            reason = numeric_exclusion_reason(raw_name, value)
            classifier_name = f"{prefix}{raw_name}"
            if reason is not None:
                if is_numeric_structure(value):
                    excluded[f"{source}:{raw_name}"] = reason
                continue
            entries.append(DimensionEntry(
                identity=f"{source}:{raw_name}",
                name=raw_name,
                raw_name=raw_name,
                source=source,
                source_file=source_file,
                source_line=lines.get(raw_name, 0),
                value=value,
                kind=infer_dimension_kind(classifier_name, value),
                feature_key=feature_for_name(classifier_name),
            ))
    return tuple(entries), excluded


DIMENSION_ENTRIES, EXCLUDED_NUMERIC_CONFIG = build_dimension_inventory()
DIMENSION_IDENTITIES = frozenset(entry.identity for entry in DIMENSION_ENTRIES)
if len(DIMENSION_IDENTITIES) != len(DIMENSION_ENTRIES):
    raise RuntimeError("Duplicate source/name identities in dimensional configuration inventory")
STATIC_NUMERIC_IDENTITIES = frozenset(
    f"{source}:{name}"
    for source, values in (("MODEL", C), ("MISSION1", M))
    for name, value in values.items()
    if is_numeric_structure(value)
)
CLASSIFIED_NUMERIC_IDENTITIES = (
    DIMENSION_IDENTITIES & STATIC_NUMERIC_IDENTITIES
) | frozenset(EXCLUDED_NUMERIC_CONFIG)
if CLASSIFIED_NUMERIC_IDENTITIES != STATIC_NUMERIC_IDENTITIES:
    raise RuntimeError(
        "Numeric source classification drift: "
        f"missing={sorted(STATIC_NUMERIC_IDENTITIES - CLASSIFIED_NUMERIC_IDENTITIES)}, "
        f"unexpected={sorted(CLASSIFIED_NUMERIC_IDENTITIES - STATIC_NUMERIC_IDENTITIES)}"
    )
EXPECTED_OPTIONAL_DIMENSION_IDENTITIES = frozenset(
    f"MODEL:{name}" for name in OPTIONAL_DIMENSION_NAMES
)
ACTUAL_OPTIONAL_DIMENSION_IDENTITIES = frozenset(
    entry.identity for entry in DIMENSION_ENTRIES if entry.value is None
)
if ACTUAL_OPTIONAL_DIMENSION_IDENTITIES != EXPECTED_OPTIONAL_DIMENSION_IDENTITIES:
    raise RuntimeError(
        "Optional-dimension classification drift: "
        f"missing={sorted(EXPECTED_OPTIONAL_DIMENSION_IDENTITIES - ACTUAL_OPTIONAL_DIMENSION_IDENTITIES)}, "
        f"unexpected={sorted(ACTUAL_OPTIONAL_DIMENSION_IDENTITIES - EXPECTED_OPTIONAL_DIMENSION_IDENTITIES)}"
    )
UNCLASSIFIED_NONE_CONFIG = sorted(
    f"{source}:{name}"
    for source, values in (("MODEL", C), ("MISSION1", M))
    for name, value in values.items()
    if name.isupper()
    and not name.startswith("_")
    and value is None
    and name not in OPTIONAL_DIMENSION_NAMES
)
if UNCLASSIFIED_NONE_CONFIG:
    raise RuntimeError(
        "None-default uppercase configuration assignments require explicit dimensional "
        f"classification: {UNCLASSIFIED_NONE_CONFIG}"
    )

CATALOG_CARDS_PER_PAGE = 3
INDEX_ENTRIES_PER_PAGE = 16
TOC_ROWS_PER_PAGE = 15
CURATED_DRAWING_PAGE_COUNT = 14
QUICK_REFERENCE_PAGE_COUNT = 6

_feature_entries = {
    rule.key: tuple(entry for entry in DIMENSION_ENTRIES if entry.feature_key == rule.key)
    for rule in FEATURE_RULES
}
_nonempty_feature_rules = tuple(rule for rule in FEATURE_RULES if _feature_entries[rule.key])
_toc_item_count = 4 + len(_nonempty_feature_rules)
TOC_PAGE_COUNT = math.ceil(_toc_item_count / TOC_ROWS_PER_PAGE)

CURATED_DRAWING_FIRST_PAGE = 2 + TOC_PAGE_COUNT
CURATED_DRAWING_LAST_PAGE = CURATED_DRAWING_FIRST_PAGE + CURATED_DRAWING_PAGE_COUNT - 1
QUICK_REFERENCE_FIRST_PAGE = CURATED_DRAWING_LAST_PAGE + 1
QUICK_REFERENCE_LAST_PAGE = QUICK_REFERENCE_FIRST_PAGE + QUICK_REFERENCE_PAGE_COUNT - 1

_catalog_page_cursor = QUICK_REFERENCE_LAST_PAGE + 1
_feature_sections = []
DIMENSION_PAGE_BY_IDENTITY: dict[str, int] = {}
for _rule in _nonempty_feature_rules:
    _entries = _feature_entries[_rule.key]
    _page_count = math.ceil(len(_entries) / CATALOG_CARDS_PER_PAGE)
    _first_page = _catalog_page_cursor
    _last_page = _first_page + _page_count - 1
    _feature_sections.append(FeatureSection(
        key=_rule.key,
        title=_rule.title,
        description=_rule.description,
        entries=_entries,
        first_page=_first_page,
        last_page=_last_page,
    ))
    for _index, _entry in enumerate(_entries):
        DIMENSION_PAGE_BY_IDENTITY[_entry.identity] = _first_page + _index // CATALOG_CARDS_PER_PAGE
    _catalog_page_cursor = _last_page + 1

FEATURE_SECTIONS = tuple(_feature_sections)
ALPHABETICAL_INDEX_FIRST_PAGE = _catalog_page_cursor
ALPHABETICAL_INDEX_PAGE_COUNT = math.ceil(len(DIMENSION_ENTRIES) / INDEX_ENTRIES_PER_PAGE)
ALPHABETICAL_INDEX_LAST_PAGE = ALPHABETICAL_INDEX_FIRST_PAGE + ALPHABETICAL_INDEX_PAGE_COUNT - 1
COVERAGE_REPORT_PAGE = ALPHABETICAL_INDEX_LAST_PAGE + 1
TOTAL_SHEETS = COVERAGE_REPORT_PAGE

DOCUMENT_SECTIONS = (
    DocumentSection(
        "Curated assembly drawings",
        "Large engineering views for the most frequently changed dimensions.",
        CURATED_DRAWING_FIRST_PAGE,
        CURATED_DRAWING_LAST_PAGE,
    ),
    DocumentSection(
        "Major-parameter quick reference",
        "Compact system-level map retained from the original guide.",
        QUICK_REFERENCE_FIRST_PAGE,
        QUICK_REFERENCE_LAST_PAGE,
    ),
    *(DocumentSection(
        section.title,
        f"{len(section.entries)} measurable variables. {section.description}",
        section.first_page,
        section.last_page,
    ) for section in FEATURE_SECTIONS),
    DocumentSection(
        "Alphabetical variable index",
        "Every measurable variable mapped to its engineering catalog drawing.",
        ALPHABETICAL_INDEX_FIRST_PAGE,
        ALPHABETICAL_INDEX_LAST_PAGE,
    ),
    DocumentSection(
        "Coverage and classification report",
        "Automatic proof that every classified dimension has a drawing and index entry.",
        COVERAGE_REPORT_PAGE,
        COVERAGE_REPORT_PAGE,
    ),
)

if frozenset(DIMENSION_PAGE_BY_IDENTITY) != DIMENSION_IDENTITIES:
    missing = sorted(DIMENSION_IDENTITIES - frozenset(DIMENSION_PAGE_BY_IDENTITY))
    raise RuntimeError(f"Dimension catalog page assignment is incomplete: {missing}")

CURRENT_SHEET = 0
DRAWN_DIMENSION_IDENTITIES: set[str] = set()
INDEXED_DIMENSION_IDENTITIES: set[str] = set()


def val(name: str, fallback):
    return C.get(name, fallback)


def cam(name: str, fallback):
    return M.get(name, fallback)


def num(value, decimals=1):
    if isinstance(value, int):
        return str(value)
    return f"{float(value):.{decimals}f}"


def mm(name: str, fallback, decimals=1):
    """Return the exact controlling model variable for a dimension label."""
    return name


def deg(name: str, fallback, decimals=1):
    """Return the exact controlling model variable for an angular label."""
    return name


def model_var(name: str):
    return name


def camera_var(name: str):
    return name


def label_font_size(label: str, base: float) -> float:
    longest = max((len(line) for line in str(label).splitlines()), default=0)
    if longest > 44:
        return min(base, 5.0)
    if longest > 34:
        return min(base, 5.5)
    if longest > 26:
        return min(base, 6.1)
    return base


def direct_purchased_wheel_drive() -> bool:
    return val(
        "CAMERA_IDLER_SECTOR_DRIVE_STYLE",
        "purchased_wheel_direct",
    ) == "purchased_wheel_direct"


def idler_sector_mesh_clearance() -> float:
    name = (
        "CAMERA_IDLER_DIRECT_SECTOR_MESH_CENTER_CLEARANCE"
        if direct_purchased_wheel_drive()
        else "CAMERA_IDLER_SECTOR_MESH_CENTER_CLEARANCE"
    )
    return float(val(name, 0.52 if direct_purchased_wheel_drive() else 0.30))


SOURCE_HASH = hashlib.sha256(
    MODEL_SOURCE.read_bytes()
    + b"\0"
    + CAMERA_SOURCE.read_bytes()
    + b"\0"
    + FAN_PRESET_SOURCE.read_bytes()
    + b"\0"
    + Path(__file__).read_bytes()
).hexdigest()[:12]
GENERATED = datetime.now(timezone.utc).strftime("%Y-%m-%d")


mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.2,
        "axes.edgecolor": INK,
        "text.color": INK,
        "pdf.fonttype": 42,
        "savefig.facecolor": WHITE,
    }
)
mpl.set_loglevel("error")


def new_sheet(number: int, title: str, subtitle: str = ""):
    global CURRENT_SHEET
    CURRENT_SHEET += 1
    number = CURRENT_SHEET
    fig = plt.figure(figsize=(11, 8.5), facecolor=WHITE)
    fig.subplots_adjust(0, 0, 1, 1)
    # Catalog section names can be substantially longer than the curated page
    # titles.  Fit every title inside the title-block border instead of letting
    # long feature names clip or cross the right edge.
    title_points = 0.865 * 11.0 * 72.0
    title_size = max(11.5, min(18.0, title_points / (0.68 * max(len(title), 1))))
    fig.text(0.055, 0.947, title, fontsize=title_size, weight="bold", color=INK)
    if subtitle:
        fig.text(0.055, 0.918, subtitle, fontsize=8.8, color=GRAY)
    fig.add_artist(plt.Line2D([0.055, 0.945], [0.902, 0.902], color=BLUE, lw=2.0))
    fig.add_artist(Rectangle((0.045, 0.035), 0.91, 0.945, transform=fig.transFigure,
                             fill=False, edgecolor=INK, lw=0.9))
    fig.add_artist(Rectangle((0.045, 0.035), 0.91, 0.055, transform=fig.transFigure,
                             facecolor=LIGHT, edgecolor=INK, lw=0.8))
    fig.text(0.058, 0.058, "HOCKEYMON_SMALL CAM CASE", fontsize=7.7, weight="bold")
    fig.text(0.294, 0.058, "CONFIGURATION DIMENSION GUIDE", fontsize=7.7)
    fig.text(0.557, 0.058, f"SOURCE {SOURCE_HASH}", fontsize=7.3)
    fig.text(0.735, 0.058, f"UTC {GENERATED}", fontsize=7.3)
    fig.text(0.858, 0.058, f"SHEET {number:02d}/{TOTAL_SHEETS:02d}", fontsize=7.7, weight="bold")
    fig.text(0.058, 0.0425, "CALLOUT TEXT = EXACT PYTHON VARIABLE NAMES | NTS | SCHEMATIC GEOMETRY USES CURRENT CONFIGURATION",
             fontsize=6.5, color=GRAY)
    return fig


def panel(fig, rect, title: str, view: str = ""):
    ax = fig.add_axes(rect)
    ax.set_facecolor("#fbfdfe")
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(GRID)
        spine.set_linewidth(0.8)
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
    ax.set_aspect("equal", adjustable="datalim")
    ax.text(0.02, 0.965, title, transform=ax.transAxes, va="top", ha="left",
            fontsize=9.5, weight="bold", color=INK,
            bbox=dict(facecolor=WHITE, edgecolor="none", pad=1.5, alpha=0.95), zorder=20)
    if view:
        ax.text(0.98, 0.965, view, transform=ax.transAxes, va="top", ha="right",
                fontsize=7.2, weight="bold", color=GRAY, zorder=20)
    return ax


def setup(ax, xmin, xmax, ymin, ymax):
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)


def centerline(ax, p1, p2):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=GRAY, lw=0.65,
            ls=(0, (7, 2, 1.5, 2)), zorder=1)


def dim_h(ax, x1, x2, y, obj_y, label, color=BLUE):
    ax.plot([x1, x1], [obj_y, y], color=color, lw=0.75)
    ax.plot([x2, x2], [obj_y, y], color=color, lw=0.75)
    ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="<|-|>",
                                 mutation_scale=8, lw=0.85, color=color))
    ax.text((x1 + x2) / 2, y, label, ha="center", va="bottom", color=color,
            fontsize=label_font_size(label, 7.7),
            bbox=dict(facecolor=WHITE, edgecolor="none", pad=0.9), zorder=15)


def dim_v(ax, y1, y2, x, obj_x, label, color=BLUE):
    ax.plot([obj_x, x], [y1, y1], color=color, lw=0.75)
    ax.plot([obj_x, x], [y2, y2], color=color, lw=0.75)
    ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle="<|-|>",
                                 mutation_scale=8, lw=0.85, color=color))
    ax.text(x, (y1 + y2) / 2, label, ha="left", va="center", rotation=90,
            color=color, fontsize=label_font_size(label, 7.7),
            bbox=dict(facecolor=WHITE, edgecolor="none", pad=0.9), zorder=15)


def dim_aligned(ax, p1, p2, offset, label, color=BLUE):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    q1 = (x1 + nx * offset, y1 + ny * offset)
    q2 = (x2 + nx * offset, y2 + ny * offset)
    ax.plot([x1, q1[0]], [y1, q1[1]], color=color, lw=0.75)
    ax.plot([x2, q2[0]], [y2, q2[1]], color=color, lw=0.75)
    ax.add_patch(FancyArrowPatch(q1, q2, arrowstyle="<|-|>", mutation_scale=8,
                                 lw=0.85, color=color))
    rotation = math.degrees(math.atan2(dy, dx))
    ax.text((q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2, label,
            ha="center", va="bottom", rotation=rotation, rotation_mode="anchor",
            color=color, fontsize=label_font_size(label, 7.7),
            bbox=dict(facecolor=WHITE, edgecolor="none", pad=0.9), zorder=15)


def leader(ax, xy, text_xy, text, color=ORANGE, align="left"):
    ax.annotate(text, xy=xy, xytext=text_xy, ha=align, va="center",
                fontsize=label_font_size(text, 7.4),
                color=color, arrowprops=dict(arrowstyle="-|>", color=color, lw=0.8),
                bbox=dict(boxstyle="round,pad=0.18", fc=WHITE, ec=color, lw=0.55), zorder=30)


def note_box(fig, rect, title, lines, accent=BLUE):
    ax = fig.add_axes(rect)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.012,rounding_size=0.02",
                                transform=ax.transAxes, facecolor=LIGHT, edgecolor=GRID, lw=0.9))
    ax.add_patch(Rectangle((0, 0), 0.012, 1, transform=ax.transAxes,
                           facecolor=accent, edgecolor="none"))
    ax.text(0.04, 0.86, title, transform=ax.transAxes, fontsize=8.2,
            weight="bold", color=accent, va="top")
    available_points = rect[2] * 11.0 * 72.0 * 0.90
    wrap_width = max(30, int(available_points / (0.55 * 6.3)))
    wrapped_lines = []
    for line in lines:
        wrapped_lines.extend(textwrap.wrap(
            str(line), width=wrap_width, break_long_words=False,
            break_on_hyphens=False, replace_whitespace=False,
        ) or [""])
    longest = max((len(line) for line in wrapped_lines), default=1)
    vertical_points = rect[3] * 8.5 * 72.0 * 0.62
    body_font_size = min(
        7.1,
        available_points / (0.55 * longest),
        vertical_points / (1.34 * max(len(wrapped_lines), 1)),
    )
    if body_font_size < 6.0:
        UNDERSIZED_NOTE_BOXES.append((title, body_font_size))
    ax.text(0.04, 0.70, "\n".join(wrapped_lines), transform=ax.transAxes, fontsize=body_font_size,
            color=INK, va="top", linespacing=1.34)
    return ax


def soft_triangle(depth=234, width=180, taper_scale=1.0, taper_start=0.55, samples=160):
    """Schematic rounded-triangle footprint in (front/rear, transverse) axes."""
    upper = []
    for index in range(samples + 1):
        u = index / samples
        x = -depth / 2 + depth * u
        # Blunt nose, widest through mid-body, rounded broad rear corners.
        core = math.sin(math.pi * (0.05 + 0.90 * u)) ** 0.42
        bias = 0.66 + 0.34 * u
        half = width / 2 * min(1.0, core * bias * 1.18)
        if u > taper_start:
            blend = (u - taper_start) / (1 - taper_start)
            blend = blend * blend * (3 - 2 * blend)
            half *= 1 - (1 - taper_scale) * blend
        upper.append((x, half))
    return upper + [(x, -y) for x, y in reversed(upper)]


def rotated_rect(cx, cy, length, width, angle_deg):
    angle = math.radians(angle_deg)
    ux, uy = math.cos(angle), math.sin(angle)
    vx, vy = -uy, ux
    return [
        (cx + sx * length / 2 * ux + sy * width / 2 * vx,
         cy + sx * length / 2 * uy + sy * width / 2 * vy)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def page_range_text(first_page: int, last_page: int) -> str:
    return str(first_page) if first_page == last_page else f"{first_page}–{last_page}"


def page_contents(pdf):
    items = list(DOCUMENT_SECTIONS)
    for page_index in range(TOC_PAGE_COUNT):
        start = page_index * TOC_ROWS_PER_PAGE
        chunk = items[start:start + TOC_ROWS_PER_PAGE]
        fig = new_sheet(None, "STRUCTURED TABLE OF CONTENTS",
                        f"Part {page_index + 1}/{TOC_PAGE_COUNT} • feature sections, catalog drawings, index and coverage proof")
        ax = fig.add_axes([0.075, 0.105, 0.85, 0.77])
        ax.axis("off")
        row_height = 1.0 / TOC_ROWS_PER_PAGE
        for row_index, section in enumerate(chunk):
            y_top = 1.0 - row_index * row_height
            y_mid = y_top - row_height * 0.47
            if row_index % 2 == 0:
                ax.add_patch(Rectangle((0, y_top - row_height + 0.005), 1, row_height - 0.01,
                                       transform=ax.transAxes, facecolor="#f7fafc", edgecolor="none"))
            sequence = start + row_index + 1
            ax.text(0.012, y_mid, f"{sequence:02d}", transform=ax.transAxes,
                    va="center", ha="left", fontsize=7.0, weight="bold", color=WHITE,
                    bbox=dict(boxstyle="round,pad=0.24", fc=BLUE, ec=BLUE))
            ax.text(0.065, y_mid + row_height * 0.14, section.title,
                    transform=ax.transAxes, va="center", ha="left",
                    fontsize=7.9, weight="bold", color=INK)
            description = textwrap.shorten(section.description, width=118, placeholder="…")
            ax.text(0.065, y_mid - row_height * 0.17, description,
                    transform=ax.transAxes, va="center", ha="left",
                    fontsize=5.6, color=GRAY)
            ax.text(0.97, y_mid, page_range_text(section.first_page, section.last_page),
                    transform=ax.transAxes, va="center", ha="right",
                    fontsize=8.2, weight="bold", color=BLUE)
            ax.plot([0.01, 0.99], [y_top - row_height, y_top - row_height],
                    transform=ax.transAxes, color=GRID, lw=0.55)
        fig.text(0.075, 0.093,
                 "Page ranges are generated from the live inventory; variable-to-drawing lookup is in the alphabetical index.",
                 fontsize=6.2, color=GRAY)
        pdf.savefig(fig)
        plt.close(fig)


CATALOG_X_MAX = 230.0
CATALOG_Y_MAX = 50.0
CATALOG_CENTER_X = CATALOG_X_MAX / 2.0


def _catalog_arrow(ax, p1, p2, color=BLUE, scale=8):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>", mutation_scale=scale,
                                 lw=0.9, color=color, zorder=8))


def _catalog_label(ax, entry: DimensionEntry, y=4.0, color=BLUE):
    ax.text(CATALOG_CENTER_X, y, entry.name, ha="center", va="center",
            fontsize=label_font_size(entry.name, 7.4),
            weight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.18", fc=WHITE, ec=color, lw=0.55),
            zorder=20)


def _catalog_scene(title, **overrides):
    scene = {
        "title": title,
        "h": (35.0, 195.0, 9.0, 14.0),
        "v": (14.0, 40.0, 205.0, 195.0),
        "gap": ((105.0, 25.0), (120.0, 25.0)),
        "diameter": (150.0, 27.0, 10.0),
        "radial": (150.0, 27.0, 10.0, 35.0),
        "angle": (65.0, 18.0, 15.0, 0.0, 35.0),
        "position": ((35.0, 14.0), (150.0, 28.0)),
        "area": (115.0, 27.0),
        "anchors": {},
        "preferred": None,
    }
    scene.update(overrides)
    return scene


def _catalog_camera_body(ax, x, y, width, height, lens=True, alpha=1.0):
    ax.add_patch(FancyBboxPatch(
        (x, y), width, height,
        boxstyle="round,pad=0,rounding_size=3",
        facecolor="#e1e5e8", edgecolor=INK, lw=1.0, alpha=alpha,
    ))
    if lens:
        radius = min(width, height) * 0.25
        center = (x + width * 0.75, y + height * 0.67)
        ax.add_patch(Circle(center, radius, facecolor="#27323b", edgecolor=INK,
                            lw=0.8, alpha=alpha))
        ax.add_patch(Circle(center, radius * 0.55, facecolor="#9bc4da",
                            edgecolor=CYAN, lw=0.6, alpha=alpha))


def _catalog_scene_mission1(ax, entry):
    name = entry.name
    _catalog_camera_body(ax, 72, 13, 86, 29)
    ax.add_patch(Rectangle((65, 9), 100, 37, fill=False, edgecolor=CYAN,
                           lw=0.9, ls="--"))
    ax.add_patch(Circle((112, 43), 2.4, facecolor=ORANGE, edgecolor=INK, lw=0.6))
    ax.add_patch(Circle((158, 27), 4.0, facecolor=PURPLE, edgecolor=INK, lw=0.6))
    preferred = None
    if "BUTTON" in name:
        preferred = "radial" if "RADIUS" in name else (
            "position" if "CENTER" in name else "h"
        )
    elif "LENS" in name:
        preferred = "radial" if "RADIUS" in name else (
            "position" if "CENTER" in name or "FACE_Y" in name else "h"
        )
    elif "_Z" in name or "HEIGHT" in name or "VERTICAL" in name:
        preferred = "v"
    elif "MIN_X" in name or "MIN_Y" in name or "MIN_Z" in name:
        preferred = "position"
    return _catalog_scene(
        "MISSION 1 BODY / REFERENCE ENVELOPE",
        h=(65, 165, 8, 9), v=(9, 46, 174, 165),
        diameter=(136.5, 32.5, 7.0), radial=(136.5, 32.5, 0.0, 7.0),
        position=((52, 10), (112, 30)), area=(112, 28), preferred=preferred,
    )


def _catalog_scene_rear_taper(ax, entry):
    ax.add_patch(Polygon([(24, 13), (207, 13), (207, 27), (166, 39), (24, 39)],
                         closed=True, facecolor="#e8f0f5", edgecolor=BLUE, lw=1.1))
    ax.plot([24, 207], [18, 18], color=GRAY, lw=0.7, ls="--")
    ax.add_patch(FancyBboxPatch((160, 36), 20, 7, boxstyle="round,pad=0,rounding_size=3",
                                facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Circle((170, 39), 3.0, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    preferred = "v" if any(token in entry.name for token in ("HEIGHT", "ANCHOR_Z")) else None
    return _catalog_scene(
        "REAR ROOF TAPER / SCREW ISLAND SECTION",
        h=(166, 207, 9, 13), v=(27, 39, 216, 207),
        gap=((154, 39), (166, 39)), diameter=(170, 39, 3),
        radial=(170, 39, 3, 10), angle=(166, 27, 13, 0, 18),
        position=((24, 13), (166, 39)), area=(170, 39), preferred=preferred,
    )


def _catalog_scene_eye(ax, entry):
    name = entry.name
    ax.add_patch(FancyBboxPatch((24, 12), 82, 31,
                                boxstyle="round,pad=0,rounding_size=7",
                                facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(FancyBboxPatch((39, 16), 52, 23,
                                boxstyle="round,pad=0,rounding_size=6",
                                facecolor=WHITE, edgecolor=ORANGE, lw=1.2))
    ax.add_patch(Circle((65, 27.5), 8.5, facecolor="#9bc4da", edgecolor=CYAN, lw=0.8))
    ax.add_patch(Rectangle((53, 35), 24, 9, facecolor=WHITE, edgecolor="none", zorder=4))
    ax.plot([53, 53, 77, 77], [43, 35, 35, 43], color=ORANGE, lw=1.0, zorder=5)
    ax.add_patch(Rectangle((137, 13), 8, 29, facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((145, 21), 27, 15, facecolor=WHITE, edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Rectangle((172, 18), 34, 21, facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
    ax.add_patch(Rectangle((137, 40), 69, 4, facecolor="#dce8ef", edgecolor=BLUE, lw=0.9))
    ax.add_patch(Rectangle((145, 36), 18, 4, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.8))
    side_tokens = ("DEPTH", "INWARD", "OUTWARD", "RADIAL", "DATUM", "EMBED", "BACKING")
    if any(token in name for token in side_tokens):
        preferred = "h"
    elif "HEIGHT" in name or "BOTTOM_OFFSET_Z" in name:
        preferred = "v"
    elif "CORNER_RADIUS" in name:
        preferred = "radial"
    elif "CLEARANCE" in name:
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "OPEN EYE MOUTH / LID-COMPLETED SECTION",
        h=(39, 91, 9, 16), v=(16, 39, 113, 106),
        gap=((145, 28), (172, 28)), diameter=(65, 27.5, 8.5),
        radial=(39, 16, 0, 7), position=((137, 13), (172, 28)),
        area=(65, 27.5), preferred=preferred,
    )


def _catalog_scene_front_stops(ax, entry):
    ax.add_patch(Rectangle((35, 11), 12, 33, facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((47, 18), 32, 19, facecolor=WHITE, edgecolor=ORANGE, lw=1.0))
    _catalog_camera_body(ax, 99, 12, 72, 29, lens=False)
    ax.add_patch(Rectangle((79, 20), 20, 16, facecolor="#9bc4da", edgecolor=CYAN, lw=0.9))
    ax.add_patch(Rectangle((88, 12), 11, 5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Rectangle((91, 36), 8, 5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Polygon([(91, 36), (76, 27), (91, 26)], closed=True,
                         facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    preferred = "angle" if "ANGLE" in entry.name else (
        "v" if any(token in entry.name for token in ("HEIGHT", "SKIN", "LAND")) else None
    )
    return _catalog_scene(
        "CAMERA FRONT DATUM / ANTI-TILT GUSSET SECTION",
        h=(79, 99, 8, 12), v=(12, 41, 180, 171),
        gap=((79, 29), (88, 29)), diameter=(94, 14.5, 2.5),
        radial=(91, 36, 0, 8), angle=(76, 27, 14, 0, 35),
        position=((47, 18), (91, 36)), area=(91, 28), preferred=preferred,
    )


def _catalog_scene_brackets(ax, entry):
    _catalog_camera_body(ax, 76, 12, 78, 27, lens=False)
    ax.add_patch(Rectangle((68, 40), 96, 5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.1))
    for x in (75, 151):
        ax.add_patch(Rectangle((x, 25), 5, 15, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
        ax.add_patch(Circle((x + 2.5, 42.5), 1.5, facecolor=WHITE, edgecolor=PURPLE, lw=0.7))
    ax.add_patch(Rectangle((65, 31), 8, 14, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    ax.add_patch(Circle((115, 40), 7, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((83, 8), 9, 4, facecolor="#dce8ef", edgecolor=BLUE, lw=0.8))
    ax.add_patch(Rectangle((139, 8), 9, 4, facecolor="#dce8ef", edgecolor=BLUE, lw=0.8))
    name = entry.name
    if "SIDE_LOCATOR" in name:
        if "HEIGHT" in name:
            preferred = "locator_height"
        elif "THICKNESS" in name:
            preferred = "locator_thickness"
        elif "CLEARANCE" in name:
            preferred = "locator_clearance"
        elif "GUSSET_DEPTH" in name:
            preferred = "gusset_depth"
        elif "GUSSET_REACH" in name:
            preferred = "gusset_reach"
        else:
            preferred = "locator_length"
    elif "DIAMETER" in name:
        preferred = "diameter"
    elif "COUNTERBORE" in name:
        preferred = "local_vertical"
    elif any(token in name for token in ("HEIGHT", "THICKNESS", "CLEARANCE_Z", "PRELOAD_Z", "DEFLECTION", "WEB")):
        preferred = "local_vertical"
    elif "PLATE_EMBED" in name:
        preferred = "locator_clearance"
    elif "OVER_CAMERA_DEPTH" in name:
        preferred = "over_camera_depth"
    elif "POST_TANGENTIAL_SPACING" in name:
        preferred = "post_spacing"
    elif "CLEARANCE" in name:
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "REMOVABLE CAMERA HOLD-DOWN / POST INTERFACE",
        h=(68, 164, 8, 12), v=(12, 45, 174, 164),
        gap=((73, 31), (76, 31)), diameter=(115, 40, 7),
        radial=(115, 40, 0, 7), position=((78, 12), (78, 42.5)),
        area=(115, 40),
        anchors={
            "local_vertical": ("v", (40, 45, 171, 164)),
            "locator_height": ("v", (31, 45, 58, 65)),
            "locator_thickness": ("h", (65, 73, 27, 31)),
            "locator_length": ("h", (65, 80, 22, 31)),
            "locator_clearance": ("gap", ((73, 34), (76, 34))),
            "gusset_depth": ("v", (31, 39, 60, 65)),
            "gusset_reach": ("h", (65, 76, 22, 31)),
            "over_camera_depth": ("h", (76, 154, 9, 12)),
            "post_spacing": ("h", (77.5, 153.5, 47, 42.5)),
        },
        preferred=preferred,
    )


def _catalog_scene_cradle(ax, entry):
    if entry.name.startswith("CAMERA_MIC_FRONT_"):
        # Front view: use the body edges, not the lens or shutter envelope.
        left, bottom, height = 79, 11, 30
        scale = height / cam("BODY_HEIGHT", 51)
        top = bottom + height
        _catalog_camera_body(ax, left, bottom, scale * cam("BODY_WIDTH", 78), height)
        outer = left + scale * C["CAMERA_MIC_FRONT_OUTER_LEFT_INSET"]
        inner = left + scale * C["CAMERA_MIC_FRONT_INNER_LEFT_INSET"]
        y = top - scale * C["CAMERA_MIC_FRONT_TOP_INSET"]
        for x in (outer, inner):
            ax.add_patch(Circle((x, y), 0.6, color=INK))
        radius = scale * C[entry.name] if entry.name.endswith("RADIUS") else 0
        if radius:
            ax.add_patch(Circle((outer, y), radius, fill=False, edgecolor=PURPLE))
        return _catalog_scene(
            "MISSION 1 FRONT / ESTIMATED MICROPHONE CENTERS",
            h=(left, inner if "INNER" in entry.name else outer, 8, y),
            v=(y, top, left - 5, outer), radial=(outer, y, 0, radius),
            preferred="v" if entry.name.endswith("TOP_INSET") else None,
        )
    ax.add_patch(Rectangle((28, 10), 175, 4, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((73, 14), 22, 4, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((137, 14), 22, 4, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    _catalog_camera_body(ax, 66, 20, 100, 23, lens=False)
    ax.add_patch(Rectangle((61, 18), 5, 18, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    ax.add_patch(Rectangle((166, 18), 5, 18, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    ax.add_patch(Rectangle((89, 26), 8, 7, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    for x in (81, 116, 151):
        ax.add_patch(FancyArrowPatch((x, 12), (x, 19), arrowstyle="-|>",
                                     mutation_scale=6, color=GREEN, lw=0.7))
    name = entry.name
    if "MIC" in name and "RADIUS" in name:
        preferred = "radial"
    elif "HEIGHT" in name or "FLOOR" in name or "VERTICAL" in name:
        preferred = "v"
    elif "CLEARANCE" in name or "GAP" in name:
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "CAMERA CRADLE / FLOOR AIRFLOW / USB ACCESS",
        h=(66, 166, 7, 10), v=(14, 20, 179, 171),
        gap=((116, 14), (116, 20)), diameter=(93, 29.5, 4),
        radial=(93, 29.5, 0, 4), position=((66, 20), (93, 29.5)),
        area=(116, 16), preferred=preferred,
    )


def _catalog_scene_lid_fasteners(ax, entry):
    ax.add_patch(Rectangle((28, 12), 174, 5, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((158, 17), 18, 22, facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((25, 38), 180, 6, facecolor="#e8f0f5", edgecolor=BLUE, lw=1.1))
    ax.add_patch(Rectangle((33, 34), 137, 4, facecolor="#e8f0f5", edgecolor=BLUE, lw=0.9))
    receiver_color = "#d8b66a" if str(val("CASE_BODY_MATERIAL_MODE", "TPU")) == "RIGID" else "#cce0ec"
    receiver_hatch = "///" if str(val("CASE_BODY_MATERIAL_MODE", "TPU")) == "RIGID" else None
    ax.add_patch(Rectangle((164, 24), 6, 14, facecolor=receiver_color, edgecolor=INK,
                           lw=0.8, hatch=receiver_hatch))
    ax.add_patch(Rectangle((165.5, 30), 3, 14, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    ax.add_patch(Rectangle((161, 40), 12, 4, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    ax.add_patch(Rectangle((25, 27), 35, 4, facecolor="#ccebd7", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((52, 23), 28, 12, facecolor="none", edgecolor=ORANGE, lw=0.9))
    name = entry.name
    preferred = "diameter" if "DIAMETER" in name else (
        "v" if any(token in name for token in ("DEPTH", "HEIGHT", "THICKNESS", "WEB", "CLEARANCE")) else None
    )
    return _catalog_scene(
        "CASE LID / HIDDEN FRONT ANCHOR / MATERIAL-AWARE M3 POST",
        h=(33, 170, 8, 12), v=(12, 44, 212, 202),
        gap=((170, 34), (176, 34)), diameter=(167, 31, 3),
        radial=(167, 31, 0, 6), position=((28, 12), (167, 31)),
        area=(167, 27), preferred=preferred,
    )


def _catalog_scene_carrier(ax, entry):
    name = entry.name
    if "_SPRING_" in name:
        ax.add_patch(Rectangle((55, 15), 130, 20, facecolor="#e1e5e8", edgecolor=BLUE))
        ax.add_patch(Rectangle((55, 19), 125, 12, facecolor=WHITE, edgecolor=BLUE))
        ax.add_patch(FancyBboxPatch((26, 20), 53, 10, boxstyle="round,pad=0,rounding_size=4",
                                    facecolor="#f3c7aa", edgecolor=ORANGE))
        ax.add_patch(Circle((70, 25), 2, edgecolor=INK, facecolor=WHITE))
        ax.plot([79+101*i/32 for i in range(33)],
                [25+4.5*math.sin(i*math.pi/2) for i in range(33)], color=GREEN)
        # Separate detail of the wire section, away from the coil OD.
        if "WIRE_DIAMETER" in name:
            ax.add_patch(Circle((207, 25), 6, facecolor="#dcebdd", edgecolor=GREEN))
            return _catalog_scene("SPRING WIRE SECTION / ENLARGED", diameter=(207, 25, 6))
        mode = name.removeprefix("CAMERA_CARRIER_SPRING_")
        anchors = {
            "OUTER_DIAMETER": ("v", (20, 30, 193, 175)),
            "PLUNGER_WIDTH": ("v", (20, 30, 17, 40)),
            "PLUNGER_TAIL": ("h", (31, 79, 39, 30)),
            "GUIDE_START": ("h", (31, 55, 10, 15)),
            "GUIDE_CLEARANCE": ("gap", ((62, 19), (62, 20))),
            "CENTER_Z": ("v", (10, 25, 193, 185)),
        }
        return _catalog_scene("RIGHT REAR SPRING GUIDE / SLIDING PLUNGER",
            h=(79, 180, 10, 19), anchors=anchors, preferred=mode if mode in anchors else "h")
    if "_RETAINER_" in name:
        # Section through the fixed post. The red printed ring catches
        # the tray. Only the inner land is loaded by the metal washer.
        ax.add_patch(Rectangle((40, 10), 150, 9, facecolor="#cce0ec", edgecolor=BLUE))
        ax.add_patch(Rectangle((83, 19), 64, 12, facecolor="#cce0ec", edgecolor=BLUE))
        ax.add_patch(Rectangle((99, 15), 32, 16, facecolor="#f3c7aa", edgecolor=ORANGE))
        for sign in (-1, 1):
            points = [(115 + sign*x, y) for x, y in
                      ((33,21),(72,21),(72,34),(52,34),(52,30),(33,30))]
            ax.add_patch(Polygon(points, facecolor="#f5cecc", edgecolor=RED))
            ax.add_patch(Rectangle((115 + sign*13, 31), sign*35, 4,
                                   facecolor="#f5cecc", edgecolor=RED))
            ax.add_patch(Rectangle((115 + sign*13, 35), sign*15, 1.5,
                                   facecolor="#e1e5e8", edgecolor=INK))
        ax.add_patch(Rectangle((103, 17), 24, 19.5, facecolor="#dcebdd", edgecolor=GREEN))
        ax.add_patch(FancyBboxPatch((92, 36.5), 46, 4.5, boxstyle="round,pad=0,rounding_size=2",
                                    facecolor="#dcebdd", edgecolor=GREEN))
        anchors = {
            "RECESS_DEPTH": ("v", (30, 34, 199, 167)),
            "RECESS_DIAMETER": ("h", (63, 167, 44, 34)),
            "INSERT_DEPTH": ("v", (15, 31, 30, 99)),
            "INSERT_LENGTH": ("v", (16, 31, 30, 99)),
            "RING_OD": ("h", (67, 163, 44, 35)),
            "RING_THICKNESS": ("v", (31, 35, 28, 67)),
            "WASHER_OD": ("h", (87, 143, 44, 36.5)),
            "WASHER_THICKNESS": ("v", (35, 36.5, 28, 87)),
            "SCREW_LENGTH": ("v", (17, 36.5, 199, 127)),
            "HEAD_HEIGHT": ("v", (36.5, 41, 199, 138)),
        }
        return _catalog_scene("RECESSED CARTRIDGE RETAINER / SECTION",
            anchors=anchors, preferred=name.removeprefix("CAMERA_CARRIER_RETAINER_"))
    if any(token in name for token in ("PIVOT", "THRUST", "WASHER")):
        ax.add_patch(Rectangle((38, 10), 154, 4, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Circle((115, 17), 15, facecolor="#dcebdd", edgecolor=GREEN, lw=1.0))
        ax.add_patch(Rectangle((110, 10), 10, 28, facecolor="#dce8ef", edgecolor=INK, lw=0.9))
        ax.add_patch(Rectangle((70, 23), 90, 5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
        ax.add_patch(Rectangle((103, 20), 24, 3, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        ax.add_patch(Circle((115, 17), 4, facecolor=WHITE, edgecolor=RED, lw=0.8))
        if "ANGLE" in name or "_DEG" in name:
            preferred = "angle"
        elif "PIVOT_PIN_DIAMETER" in name:
            preferred = "pivot_pin_diameter"
        elif any(token in name for token in ("DIAMETER", "_OD", "_ID")):
            preferred = "diameter"
        elif "RADIAL_WALL" in name:
            preferred = "pivot_wall"
        elif "BRIDGE_WIDTH" in name:
            preferred = "bridge_width"
        elif "THRUST_WASHER_THICKNESS" in name:
            preferred = "washer_thickness"
        elif "THRUST_PAD_HEIGHT" in name:
            preferred = "pad_height"
        elif "PIN_HEIGHT" in name or "ENGAGEMENT" in name:
            preferred = "pin_height"
        elif "CLEARANCE" in name:
            preferred = "stack_clearance"
        elif "RADIAL" in name or "TANGENTIAL" in name or "OFFSET" in name:
            preferred = "position"
        else:
            preferred = "v"
        return _catalog_scene(
            "ROTATING CARRIER PIVOT / THRUST STACK SECTION",
            h=(100, 130, 7, 10), v=(10, 38, 202, 192),
            gap=((103, 21.5), (110, 21.5)), diameter=(115, 17, 15),
            radial=(115, 17, 0, 15), position=((38, 10), (115, 17)),
            angle=(115, 17, 16, -12, 12), area=(115, 17),
            anchors={
                "pivot_pin_diameter": ("diameter", (115, 17, 4)),
                "pivot_wall": ("radial", (115, 17, 4, 15)),
                "bridge_width": ("h", (70, 160, 31, 28)),
                "washer_thickness": ("v", (20, 23, 99, 103)),
                "pad_height": ("v", (23, 28, 166, 160)),
                "pin_height": ("v", (10, 38, 126, 120)),
                "stack_clearance": ("gap", ((115, 14), (115, 17))),
            },
            preferred=preferred,
        )
    if "FRONT_STOP" in name or "SERVICE_NOSE_NOTCH" in name:
        ax.add_patch(FancyBboxPatch((25, 12), 112, 29,
                                    boxstyle="round,pad=0,rounding_size=6",
                                    facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
        ax.add_patch(Rectangle((47, 16), 72, 20, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
        ax.add_patch(Polygon([(25, 21), (13, 27), (25, 33), (47, 33), (47, 21)],
                             closed=True, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
        for x in (65, 105):
            ax.add_patch(Circle((x, 26), 7, facecolor="#dce8ef", edgecolor=BLUE, lw=0.9))
            ax.add_patch(Circle((x, 26), 2.5, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        ax.add_patch(Rectangle((13, 24), 18, 6, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        ax.add_patch(Rectangle((157, 10), 61, 5, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((169, 15), 37, 25, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
        ax.add_patch(Rectangle((184, 15), 7, 23, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        ax.add_patch(Rectangle((181, 35), 13, 5, facecolor=WHITE, edgecolor=RED, lw=0.8))
        if "RECEIVER_BOSS_DIAMETER" in name:
            preferred = "boss_diameter"
        elif "INSERT_HOLE_DIAMETER" in name:
            preferred = "insert_diameter"
        elif "INSERT_LEADIN_DIAMETER" in name:
            preferred = "leadin_diameter"
        elif "SCREW_HEAD_DIAMETER" in name:
            preferred = "head_diameter"
        elif "SEATING_FOOT_DIAMETER" in name:
            preferred = "foot_diameter"
        elif "INSERT_DEPTH" in name or "SCREW_HEAD_DEPTH" in name:
            preferred = "insert_depth"
        elif "MIN_BOTTOM_WEB" in name:
            preferred = "bottom_web"
        elif "MIN_RADIAL_WALL" in name:
            preferred = "boss_wall"
        elif "SCREW_SPACING" in name:
            preferred = "screw_spacing"
        elif "NOSE" in name and ("RADIAL_DEPTH" in name or "OUTWARD_EXTENSION" in name):
            preferred = "nose_depth"
        elif "NOSE" in name and ("TANGENTIAL" in name or "WIDTH" in name):
            preferred = "nose_width"
        elif "WIDTH" in name or "ROOT_LENGTH" in name:
            preferred = "stop_width"
        elif "CLEARANCE" in name or "OVERLAP" in name:
            preferred = "stop_clearance"
        else:
            preferred = None
        return _catalog_scene(
            "REMOVABLE CARRIER FRONT STOP / BOSSES / SERVICE NOTCH",
            h=(25, 137, 8, 12), v=(10, 40, 224, 218),
            gap=((137, 27), (145, 27)), diameter=(65, 26, 7),
            radial=(65, 26, 2.5, 7), position=((25, 12), (65, 26)),
            area=(83, 26),
            anchors={
                "boss_diameter": ("diameter", (65, 26, 7)),
                "insert_diameter": ("diameter", (65, 26, 2.5)),
                "leadin_diameter": ("diameter", (65, 26, 3.3)),
                "head_diameter": ("h", (181, 194, 43, 40)),
                "foot_diameter": ("diameter", (105, 26, 6)),
                "insert_depth": ("v", (15, 38, 212, 206)),
                "bottom_web": ("v", (10, 15, 224, 218)),
                "boss_wall": ("radial", (65, 26, 2.5, 7)),
                "screw_spacing": ("h", (65, 105, 44, 33)),
                "nose_depth": ("h", (13, 47, 8, 21)),
                "nose_width": ("v", (21, 33, 8, 13)),
                "stop_width": ("h", (25, 137, 8, 12)),
                "stop_clearance": ("gap", ((137, 27), (145, 27))),
            },
            preferred=preferred,
        )
    ax.add_patch(FancyBboxPatch((58, 12), 114, 31, boxstyle="round,pad=0,rounding_size=8",
                                facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Polygon(rotated_rect(113, 28, 77, 24, 8), closed=True,
                         facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
    ax.add_patch(Circle((92, 27), 3, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    ax.add_patch(Wedge((92, 27), 27, 205, 335, width=5,
                       facecolor="#d8b66a", edgecolor=PURPLE, lw=0.9))
    ax.add_patch(Rectangle((160, 20), 12, 16, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Arc((92, 27), 73, 55, theta1=-12, theta2=12, edgecolor=GREEN, lw=1.0))
    if any(token in name for token in ("DEG", "YAW", "ANGLE")):
        preferred = "angle"
    elif "CLEARANCE" in name or "GAP" in name:
        preferred = "gap"
    elif "GUIDE_HEIGHT" in name:
        preferred = "guide_height"
    elif "GUIDE_THICKNESS" in name or "GUIDE_TRAY_EMBED" in name:
        preferred = "guide_thickness"
    elif "TRAY_THICKNESS" in name:
        preferred = "tray_thickness"
    elif "FRONT_STOP" in name and "WIDTH" in name:
        preferred = "front_stop_width"
    else:
        preferred = None
    return _catalog_scene(
        "ROTATING CAMERA CARTRIDGE / SERVICE SWEEP PLAN",
        h=(58, 172, 8, 12), v=(12, 43, 181, 172),
        gap=((160, 28), (172, 28)), diameter=(92, 27, 3),
        radial=(92, 27, 3, 27), angle=(92, 27, 25, -12, 12),
        position=((92, 27), (151, 30)), area=(115, 27),
        anchors={
            "guide_height": ("v", (20, 36, 177, 172)),
            "guide_thickness": ("h", (160, 172, 17, 20)),
            "tray_thickness": ("v", (12, 17, 52, 58)),
            "front_stop_width": ("h", (160, 172, 39, 36)),
        },
        preferred=preferred,
    )


def _catalog_scene_worm(ax, entry):
    name = entry.name
    if "_CAP_" in name:
        ax.add_patch(Rectangle((38, 9), 154, 5, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((91, 17), 48, 15, facecolor="#dce8ef", edgecolor=BLUE, lw=0.9))
        ax.add_patch(Circle((115, 25), 7, facecolor=WHITE, edgecolor=RED, lw=0.9))
        ax.add_patch(Rectangle((111, 29), 8, 5, facecolor="#e8dff3", edgecolor=PURPLE, lw=0.9))
        ax.add_patch(Polygon([(82, 29), (91, 38), (139, 38), (148, 29), (148, 43), (82, 43)],
                             closed=True, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
        for x in (91, 139):
            ax.add_patch(Circle((x, 36), 4.5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
            ax.add_patch(Circle((x, 36), 1.8, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        ax.add_patch(Rectangle((166, 14), 16, 28, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
        ax.add_patch(Rectangle((169, 19), 10, 17, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
        if "INSERT_HOLE_DIAMETER" in name or "SCREW_CLEARANCE" in name:
            preferred = "insert_diameter"
        elif "INSERT_LEADIN_DIAMETER" in name:
            preferred = "leadin_diameter"
        elif "EAR_DIAMETER" in name:
            preferred = "ear_diameter"
        elif "INSERT_DEPTH" in name or "INSERT_LEADIN_DEPTH" in name:
            preferred = "insert_depth"
        elif "TOTAL_WIDTH" in name:
            preferred = "cap_width"
        elif "SCREW_SPACING" in name:
            preferred = "screw_spacing"
        elif "SCREW_AXIAL" in name:
            preferred = "axial_screw"
        elif "KEY_CLEARANCE" in name:
            preferred = "key_clearance"
        elif "KEY_WIDTH" in name:
            preferred = "key_width"
        elif "KEY_DEPTH" in name or "KEY_HEIGHT" in name:
            preferred = "key_height"
        elif "LAND_WIDTH" in name:
            preferred = "land_width"
        elif "BEARING_ROOF" in name:
            preferred = "bearing_roof"
        elif "KEY_ROOF" in name:
            preferred = "key_roof"
        elif "SEAT_ABOVE_SHAFT" in name:
            preferred = "seat_height"
        elif "CLEARANCE" in name:
            preferred = "cap_clearance"
        elif "LIFT" in name:
            preferred = "lift"
        else:
            preferred = None
        return _catalog_scene(
            "REMOVABLE WORM JOURNAL CAP / KEY / INSERT DETAIL",
            h=(82, 148, 7, 29), v=(14, 43, 198, 192),
            gap=((139, 25), (148, 25)), diameter=(115, 25, 7),
            radial=(115, 25, 7, 24), position=((38, 9), (115, 25)),
            area=(115, 34),
            anchors={
                "insert_diameter": ("diameter", (91, 36, 1.8)),
                "leadin_diameter": ("diameter", (91, 36, 2.5)),
                "ear_diameter": ("diameter", (91, 36, 4.5)),
                "insert_depth": ("v", (19, 36, 186, 182)),
                "cap_width": ("h", (82, 148, 7, 29)),
                "screw_spacing": ("h", (91, 139, 46, 36)),
                "axial_screw": ("v", (19, 36, 186, 182)),
                "key_clearance": ("gap", ((109.5, 31.5), (111, 31.5))),
                "key_width": ("h", (111, 119, 16, 29)),
                "key_height": ("v", (29, 34, 124, 119)),
                "land_width": ("h", (119, 127, 16, 29)),
                "bearing_roof": ("v", (32, 38, 153, 148)),
                "key_roof": ("v", (34, 38, 126, 119)),
                "seat_height": ("v", (25, 29, 105, 111)),
                "cap_clearance": ("gap", ((148, 36), (153, 36))),
                "lift": ("v", (9, 14, 198, 192)),
            },
            preferred=preferred,
        )
    ax.plot([25, 207], [27, 27], color=INK, lw=2.0)
    for x in range(82, 139, 8):
        ax.plot([x - 5, x + 5], [20, 34], color=PURPLE, lw=1.1)
    for x in (54, 166):
        ax.add_patch(Rectangle((x - 13, 16), 26, 22, facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((x - 14, 34), 28, 7, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
        ax.add_patch(Circle((x, 27), 5, facecolor=WHITE, edgecolor=RED, lw=0.8))
    ax.add_patch(Rectangle((199, 10), 8, 34, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Circle((203, 27), 8, facecolor="#dcebdd", edgecolor=GREEN, lw=0.8))
    if any(token in name for token in ("DIAMETER", "BORE", "_OD")):
        preferred = "diameter"
    elif "CLEARANCE" in name or "BACKLASH" in name:
        preferred = "gap"
    elif any(token in name for token in ("LENGTH", "WIDTH", "THICKNESS", "OUTSET", "INWARD", "SETBACK")):
        preferred = "shaft_axis"
    elif "FLOOR" in name or "TOP_CLEARANCE" in name or "RADIAL_WEB" in name:
        preferred = "radial_stack"
    else:
        preferred = None
    return _catalog_scene(
        "WORM SHAFT / SPLIT JOURNALS / WALL PORT SECTION",
        h=(25, 207, 9, 16), v=(16, 41, 217, 207),
        gap=((67, 27), (82, 27)), diameter=(54, 27, 5),
        radial=(203, 27, 0, 8), position=((25, 27), (54, 27)),
        area=(110, 27),
        anchors={
            "shaft_axis": ("h", (25, 207, 9, 16)),
            "radial_stack": ("v", (16, 38, 214, 207)),
        },
        preferred=preferred,
    )


def _catalog_scene_idler(ax, entry):
    ax.add_patch(Rectangle((40, 10), 150, 4, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((112, 12), 6, 31, facecolor="#d8b66a", edgecolor=INK, lw=0.9))
    ax.add_patch(Rectangle((88, 18), 54, 11, facecolor="#e8dff3", edgecolor=PURPLE, lw=1.0))
    ax.add_patch(Rectangle((99, 29), 32, 8, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Circle((115, 23.5), 3.2, facecolor=WHITE, edgecolor=RED, lw=0.8))
    ax.add_patch(Rectangle((82, 40), 66, 5, facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Rectangle((95, 37), 8, 3, facecolor="#dce8ef", edgecolor=BLUE, lw=0.8))
    ax.add_patch(Rectangle((127, 37), 8, 3, facecolor="#dce8ef", edgecolor=BLUE, lw=0.8))
    name = entry.name
    if "OUTER_DIAMETER" in name:
        preferred = "wheel_diameter"
    elif "PINION_HUB_DIAMETER" in name or "HUB_DIAMETER" in name:
        preferred = "hub_diameter"
    elif ("CAP_" in name and any(token in name for token in ("INSERT_HOLE_DIAMETER", "INSERT_LEADIN_DIAMETER"))) or "CAP_POST_DIAMETER" in name or "SCREW_HEAD_DIAMETER" in name:
        preferred = "cap_post_diameter"
    elif "BEARING_OD" in name or "LOWER_BUSHING_DIAMETER" in name or "BEARING_POCKET_DIAMETER" in name:
        preferred = "bearing_diameter"
    elif "TOP_COLLAR_DIAMETER" in name:
        preferred = "cap_post_diameter"
    elif any(token in name for token in ("DIAMETER", "BORE", "_OD")):
        preferred = "diameter"
    elif "CLEARANCE" in name or "BACKLASH" in name or "GAP" in name:
        preferred = "stack_gap"
    elif "CAP_WIDTH" in name:
        preferred = "cap_width"
    elif "CAP_ARM_WIDTH" in name:
        preferred = "cap_arm_width"
    elif "CAP_THICKNESS" in name:
        preferred = "cap_thickness"
    elif "CAP_INSERT_DEPTH" in name or "SCREW_HEAD_DEPTH" in name:
        preferred = "cap_insert_depth"
    elif "TOTAL_HEIGHT" in name:
        preferred = "v"
    elif "TOOTH_FACE_HEIGHT" in name or "PINION_FACE_WIDTH" in name:
        preferred = "wheel_height"
    elif "HUB_HEIGHT" in name or "HUB_EXTENSION" in name:
        preferred = "hub_height"
    elif "BEARING_WIDTH" in name:
        preferred = "bearing_height"
    elif "COLLAR_HEIGHT" in name:
        preferred = "collar_height"
    elif "HEIGHT" in name or "DEPTH" in name or "THICKNESS" in name:
        preferred = "local_vertical"
    elif "TANGENTIAL_OFFSET" in name:
        preferred = "position"
    else:
        preferred = None
    return _catalog_scene(
        "VERTICAL IDLER SHAFT / WHEEL / REMOVABLE CAP STACK",
        h=(88, 142, 8, 10), v=(10, 45, 158, 148),
        gap=((115, 29), (115, 37)), diameter=(115, 23.5, 3.2),
        radial=(115, 23.5, 3.2, 27), position=((40, 10), (115, 23.5)),
        area=(115, 24),
        anchors={
            "wheel_diameter": ("h", (88, 142, 16, 18)),
            "hub_diameter": ("h", (99, 131, 32, 29)),
            "cap_post_diameter": ("h", (95, 103, 35, 37)),
            "bearing_diameter": ("h", (99, 131, 16, 18)),
            "stack_gap": ("gap", ((115, 29), (115, 37))),
            "cap_width": ("h", (82, 148, 48, 45)),
            "cap_arm_width": ("h", (95, 103, 35, 37)),
            "cap_thickness": ("v", (40, 45, 154, 148)),
            "cap_insert_depth": ("v", (37, 45, 157, 148)),
            "wheel_height": ("v", (18, 29, 148, 142)),
            "hub_height": ("v", (29, 37, 137, 131)),
            "bearing_height": ("v", (18, 29, 148, 142)),
            "collar_height": ("v", (37, 40, 140, 135)),
            "local_vertical": ("v", (18, 29, 148, 142)),
        },
        preferred=preferred,
    )


def _catalog_scene_gear_mesh(ax, entry):
    ax.add_patch(Wedge((91, 25), 34, 195, 345, width=9,
                       facecolor="#f3c7aa", edgecolor=ORANGE, lw=1.0))
    ax.add_patch(Circle((143, 25), 18, facecolor="#e8dff3", edgecolor=PURPLE, lw=1.1))
    ax.add_patch(Circle((143, 25), 4, facecolor=WHITE, edgecolor=RED, lw=0.8))
    for index in range(16):
        angle = 2 * math.pi * index / 16
        x1, y1 = 143 + 18 * math.cos(angle), 25 + 18 * math.sin(angle)
        x2, y2 = 143 + 21 * math.cos(angle), 25 + 21 * math.sin(angle)
        ax.plot([x1, x2], [y1, y2], color=PURPLE, lw=0.7)
    ax.plot([91, 143], [25, 25], color=GRAY, lw=0.7, ls="--")
    ax.add_patch(Arc((91, 25), 46, 46, theta1=205, theta2=335, edgecolor=GREEN, lw=1.0))
    preferred = "angle" if "DEG" in entry.name or "ANGLE" in entry.name else (
        "radial" if "RADIUS" in entry.name else (
            "gap" if "CLEARANCE" in entry.name or "BACKLASH" in entry.name or "ENGAGEMENT" in entry.name else None
        )
    )
    return _catalog_scene(
        "CARRIER SECTOR / PURCHASED IDLER GEAR MESH PLAN",
        h=(91, 143, 8, 25), v=(7, 43, 171, 161),
        gap=((125, 25), (128, 25)), diameter=(143, 25, 18),
        radial=(91, 25, 9, 34), angle=(91, 25, 23, 205, 335),
        position=((91, 25), (143, 25)), area=(126, 25), preferred=preferred,
    )


def _catalog_scene_acoustic(ax, entry):
    name = entry.name
    hardware_tokens = ("LID_", "BASE_", "BOOT_SEAL", "TROUGH_BOOT", "DRIVER")
    if any(token in name for token in hardware_tokens):
        ax.add_patch(Rectangle((25, 9), 180, 4, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((72, 14), 104, 4, facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((72, 18), 5, 20, facecolor="#dce8ef", edgecolor=BLUE, lw=0.9))
        ax.add_patch(Rectangle((171, 18), 5, 20, facecolor="#dce8ef", edgecolor=BLUE, lw=0.9))
        ax.add_patch(Rectangle((70, 39), 108, 5, facecolor="#e8f0f5", edgecolor=BLUE, lw=1.0))
        ax.add_patch(Rectangle((178, 19), 13, 18, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
        ax.add_patch(Rectangle((191, 17), 20, 22, facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
        ax.add_patch(Rectangle((116, 13), 8, 26, facecolor="#d8b66a", edgecolor=INK, lw=0.8))
        ax.add_patch(Circle((120, 41.5), 2.2, facecolor=WHITE, edgecolor=PURPLE, lw=0.7))
        if "COUNTERBORE_DEPTH" in name:
            preferred = "counterbore_depth"
        elif "MIN_COUNTERBORE_FLOOR" in name or "MIN_ANNULAR_WEB" in name:
            preferred = "counterbore_floor"
        elif "DIAMETER" in name or "BORE" in name:
            preferred = "diameter"
        elif "TROUGH_BOOT_OPENING_SIZE" in name:
            preferred = "boot_opening"
        elif "BOOT_SEAL_WALL" in name:
            preferred = "boot_wall"
        elif "TROUGH_BOOT_OPENING_RADIAL_MARGIN" in name:
            preferred = "boot_margin"
        elif "CLEARANCE" in name or "COMPRESSION" in name:
            preferred = "gap"
        elif "LID_THICKNESS" in name:
            preferred = "lid_thickness"
        elif "LID_KEY_DEPTH" in name:
            preferred = "lid_key_depth"
        elif "INSERT_DEPTH" in name:
            preferred = "insert_depth"
        elif "ISOLATOR_THICKNESS" in name:
            preferred = "isolator_thickness"
        elif "BOSS_HEIGHT" in name:
            preferred = "boss_height"
        elif "MIN_FLOOR" in name:
            preferred = "base_floor"
        else:
            preferred = "v"
        return _catalog_scene(
            "FAN / COMPLIANT BOOT / TROUGH / SEALED LID SECTION",
            h=(178, 211, 7, 9), v=(13, 44, 218, 211),
            gap=((176, 28), (178, 28)), diameter=(120, 41.5, 2.2),
            radial=(120, 41.5, 2.2, 7), position=((25, 9), (120, 26)),
            area=(124, 28),
            anchors={
                "boot_opening": ("h", (178, 191, 8, 19)),
                "boot_wall": ("h", (178, 181, 15, 19)),
                "boot_margin": ("gap", ((176, 28), (178, 28))),
                "lid_thickness": ("v", (39, 44, 184, 178)),
                "lid_key_depth": ("v", (36, 39, 184, 178)),
                "counterbore_depth": ("v", (39, 44, 130, 124)),
                "counterbore_floor": ("v", (36, 39, 130, 124)),
                "insert_depth": ("v", (13, 39, 130, 124)),
                "isolator_thickness": ("v", (9, 13, 211, 205)),
                "boss_height": ("v", (13, 18, 66, 72)),
                "base_floor": ("v", (9, 13, 211, 205)),
            },
            preferred=preferred,
        )
    ax.add_patch(Rectangle((39, 11), 135, 32, facecolor="#e8f0f6", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((174, 15), 18, 24, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((192, 13), 22, 28, facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
    for index, x in enumerate((67, 96, 125)):
        y = 13 if index % 2 == 0 else 25
        ax.add_patch(FancyBboxPatch((x, y), 4, 17, boxstyle="round,pad=0,rounding_size=2",
                                    facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.8))
    ax.add_patch(Rectangle((35, 15), 8, 10, facecolor=WHITE, edgecolor=GREEN, lw=0.8))
    ax.add_patch(Rectangle((35, 29), 8, 10, facecolor=WHITE, edgecolor=GREEN, lw=0.8))
    for y in (20, 34):
        ax.add_patch(FancyArrowPatch((207, y), (43, y), arrowstyle="-|>",
                                     mutation_scale=7, connectionstyle="arc3,rad=.10",
                                     color=GREEN, lw=0.9))
    if "ANGLE" in name or "YAW" in name:
        preferred = "angle"
    elif "RADIUS" in name:
        preferred = "radial"
    elif "DIVIDED_INLET_DEPTH" in name:
        preferred = "inlet_depth"
    elif "PLENUM_DEPTH" in name:
        preferred = "plenum_depth"
    elif "BAFFLE_THICKNESS" in name:
        preferred = "baffle_thickness"
    elif "BAFFLE_WIDTH" in name:
        preferred = "baffle_width"
    elif "WALL_THICKNESS" in name:
        preferred = "wall_thickness"
    elif "PLENUM_SIDE_EXPANSION" in name:
        preferred = "side_expansion"
    elif "PATH_SPLIT_OFFSET" in name:
        preferred = "split_offset"
    elif "OUTLET_HEIGHT" in name:
        preferred = "outlet_height"
    elif "REMESH_VOXEL_SIZE" in name or "FLOW_PROBE_THICKNESS" in name:
        preferred = "local_thickness"
    else:
        preferred = None
    return _catalog_scene(
        "DIVIDED ACOUSTIC LABYRINTH / CAMERA OUTLETS PLAN",
        h=(39, 174, 8, 11), v=(11, 43, 222, 214),
        gap=((170, 27), (174, 27)), diameter=(203, 27, 10),
        radial=(69, 30, 0, 8), angle=(39, 27, 14, -8, 8),
        position=((174, 27), (43, 27)), area=(105, 27),
        anchors={
            "inlet_depth": ("h", (39, 67, 8, 13)),
            "plenum_depth": ("h", (125, 174, 8, 13)),
            "baffle_thickness": ("h", (67, 71, 46, 42)),
            "baffle_width": ("v", (13, 30, 76, 71)),
            "wall_thickness": ("h", (39, 43, 8, 15)),
            "side_expansion": ("v", (11, 43, 180, 174)),
            "split_offset": ("v", (25, 27, 131, 125)),
            "outlet_height": ("v", (15, 39, 198, 192)),
            "local_thickness": ("h", (125, 129, 46, 42)),
        },
        preferred=preferred,
    )


def _catalog_scene_rear_fans(ax, entry):
    ax.add_patch(Rectangle((23, 10), 75, 34, facecolor="#edf4f7", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((37, 12), 47, 30, facecolor=WHITE, edgecolor=GREEN, lw=1.1))
    ax.add_patch(Circle((60.5, 27), 12, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Circle((60.5, 27), 6, facecolor=WHITE, edgecolor=CYAN, lw=0.8))
    for x in (45, 76):
        for y in (18, 36):
            ax.add_patch(Circle((x, y), 1.5, facecolor=WHITE, edgecolor=PURPLE, lw=0.7))
    ax.add_patch(Rectangle((130, 9), 7, 35, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((137, 14), 22, 26, facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
    ax.add_patch(Rectangle((159, 17), 13, 20, facecolor="#dcebdd", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((172, 15), 30, 24, facecolor="#e8f0f6", edgecolor=BLUE, lw=0.9))
    name = entry.name
    if "PAD_SIZE" in name:
        preferred = "pad_size"
    elif "PAD_GAP" in name:
        preferred = "pad_gap"
    elif "CENTERLINE_OFFSET" in name or "CENTER_TANGENTS" in name:
        preferred = "fan_position"
    elif "CENTER_Z" in name:
        preferred = "fan_center_z"
    elif "WALL_ANGLE_SAMPLE_DISTANCE" in name:
        preferred = "wall_sample"
    elif "PAD_FACE_OUTSET" in name:
        preferred = "pad_outset"
    elif "MOUNT_SPACING" in name:
        preferred = "mount_spacing"
    elif "MOUNT_HOLE_DIAMETER" in name or "SCREW_CLEARANCE" in name:
        preferred = "mount_hole_diameter"
    elif "AIR_OPENING_DIAMETER" in name or "GASKET_INNER_DIAMETER" in name:
        preferred = "diameter"
    elif "HUB_DIAMETER" in name:
        preferred = "hub_diameter"
    elif "SLEEVE_OUTER_DIAMETER" in name:
        preferred = "mount_sleeve_diameter"
    elif "FRAME_SIZE" in name or "GASKET_OUTER_SIZE" in name:
        preferred = "frame_size"
    elif "FAN_DEPTH" in name:
        preferred = "fan_depth"
    elif "GASKET_THICKNESS" in name:
        preferred = "gasket_thickness"
    elif "BODY_CLEARANCE" in name:
        preferred = "gap"
    elif "CUTTER_INWARD_EXTENSION" in name:
        preferred = "cutter_extension"
    elif "MIN_WEB" in name:
        preferred = "pad_web"
    elif "AUTO_LID_POST_MAX_X" in name:
        preferred = "fan_position"
    else:
        preferred = None
    return _catalog_scene(
        f"{C['REAR_FAN_FRAME_SIZE']:g} MM FAN PAD ELEVATION / FAN-TO-BOOT SECTION",
        h=(137, 159, 7, 9), v=(10, 44, 211, 202),
        gap=((159, 27), (172, 27)), diameter=(60.5, 27, 12),
        radial=(60.5, 27, 0, 12), position=((23, 10), (60.5, 27)),
        area=(60.5, 27),
        anchors={
            "pad_size": ("h", (23, 98, 7, 10)),
            "pad_gap": ("gap", ((98, 27), (105, 27))),
            "fan_position": ("position", ((23, 10), (60.5, 27))),
            "fan_center_z": ("v", (10, 27, 105, 98)),
            "wall_sample": ("h", (130, 137, 7, 9)),
            "pad_outset": ("h", (130, 137, 47, 44)),
            "mount_spacing": ("h", (45, 76, 47, 36)),
            "mount_hole_diameter": ("diameter", (45, 18, 1.5)),
            "hub_diameter": ("diameter", (60.5, 27, 6)),
            "mount_sleeve_diameter": ("diameter", (76, 36, 2.2)),
            "frame_size": ("h", (37, 84, 47, 42)),
            "fan_depth": ("h", (137, 159, 7, 9)),
            "gasket_thickness": ("h", (159, 172, 42, 37)),
            "cutter_extension": ("h", (172, 202, 42, 39)),
            "pad_web": ("h", (23, 37, 47, 44)),
        },
        preferred=preferred,
    )


def _catalog_scene_bottom_mount(ax, entry):
    if entry.name in {"BOTTOM_MOUNT_BRACKET_POST_RIM_OVERLAP_ENABLED",
                       "BOTTOM_MOUNT_NUT_POST_MAX_EDGE_OVERLAP"}:
        boss = C["BOTTOM_MOUNT_NUT_HOLDER_OUTER_DIAMETER"] / 2
        post = C["CAMERA_BRACKET_POST_BASE_DIAMETER"] / 2
        overlap = C["BOTTOM_MOUNT_NUT_POST_MAX_EDGE_OVERLAP"]
        support = ((C["BOTTOM_MOUNT_POST_DIAMETER"]
                    + C["BOTTOM_MOUNT_POST_RECESS_DIAMETER_CLEARANCE"]) / 2
                   + C["BOTTOM_MOUNT_RECESSED_SUPPORT_WALL_THICKNESS"])
        ax.add_patch(Circle((110, 25), support, facecolor=LIGHT, edgecolor=GREEN))
        ax.add_patch(Circle((110 + boss + post - overlap, 25), post,
                            facecolor="#d8e0e5", edgecolor=GRAY))
        ax.add_patch(Circle((110, 25), boss, facecolor="#dcebdd", edgecolor=GREEN))
        ax.add_patch(Circle((110, 25), C["BOTTOM_MOUNT_HOLE_DIAMETER"] / 2,
                            facecolor=WHITE, edgecolor=INK))
        return _catalog_scene(
            "FLAT MOUNT / BRACKET-POST CONTACT, PLAN",
            h=(110 - boss, 110 + boss, 5, 13), v=(13, 37, 150, 122),
            gap=((110 + boss - overlap, 25), (110 + boss, 25)),
            position=((110, 25), (110 + boss + post - overlap, 25)),
            area=(110, 25), preferred="gap")
    ax.add_patch(Rectangle((25, 9), 180, 6, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Polygon([(81, 9), (149, 3), (149, 15), (81, 15)], closed=True,
                         facecolor="#ccebd7", edgecolor=GREEN, lw=1.0))
    ax.add_patch(Polygon([(91, 8), (139, 4), (140, 0), (92, 4)], closed=True,
                         facecolor="#d8e0e5", edgecolor=GRAY, lw=0.9))
    ax.add_patch(Rectangle((81, 15), 68, 27, facecolor="#dcebdd", edgecolor=GREEN, lw=1.0))
    ax.add_patch(Rectangle((100, 18), 30, 12, facecolor="#d8b66a", edgecolor=INK, lw=0.9,
                           hatch="///"))
    ax.add_patch(Rectangle((109, 7), 12, 35, facecolor=WHITE, edgecolor=INK, lw=0.8))
    ax.add_patch(Polygon([(100, 30), (94, 35), (100, 38), (108, 31)], closed=True,
                         facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    ax.add_patch(Polygon([(130, 30), (136, 35), (130, 38), (122, 31)], closed=True,
                         facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    name = entry.name
    if "FORWARD_TILT" in name:
        preferred = "mount_tilt"
    elif "POST_DIAMETER" in name:
        preferred = "post_diameter"
    elif "POST_SEAT_EDGE_MARGIN" in name:
        preferred = "seat_margin"
    elif "HOLDER_OUTER_DIAMETER" in name:
        preferred = "holder_diameter"
    elif "DIAMETER" in name:
        preferred = "diameter"
    elif "ACROSS_FLATS" in name:
        preferred = "nut_width"
    elif "ROTATION" in name:
        preferred = "angle"
    elif "HOLE_LATERAL_TARGET" in name or "HOLE_SEARCH" in name:
        preferred = "hole_position"
    elif name == "BOTTOM_MOUNT_NUT_THICKNESS":
        preferred = "nut_thickness"
    elif "SNAP_LIP_HEIGHT" in name:
        preferred = "lip_height"
    elif "SNAP_LIP_PROJECTION" in name:
        preferred = "lip_projection"
    elif "SNAP_LIP_WIDTH" in name:
        preferred = "lip_width"
    elif "FLEX_WALL_THICKNESS" in name:
        preferred = "flex_wall"
    elif "RELIEF_DEPTH" in name:
        preferred = "relief_depth"
    elif "SIDE_SLOT_WIDTH" in name:
        preferred = "side_slot"
    elif "FLEX_HEIGHT" in name:
        preferred = "flex_height"
    elif "SNAP_ROOT_EMBED" in name:
        preferred = "lip_embed"
    elif "HOLDER_MIN_WALL" in name:
        preferred = "holder_wall"
    elif "MIN_SEAT_WIDTH" in name:
        preferred = "seat_width"
    elif any(token in name for token in ("CLEARANCE", "INTERFERENCE", "TOLERANCE")):
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "CAPTIVE 1/4-20 NUT BOSS / SNAP-LIP SECTION",
        h=(81, 149, 7, 9), v=(9, 42, 159, 149),
        gap=((100, 24), (109, 24)), diameter=(115, 27, 6),
        radial=(115, 27, 6, 34), angle=(115, 9, 14, 0, 20),
        position=((25, 9), (115, 27)), area=(115, 27),
        anchors={
            "holder_diameter": ("h", (81, 149, 7, 9)),
            "post_diameter": ("h", (91, 139, 0, 4)),
            "seat_margin": ("h", (81, 91, 3, 8)),
            "mount_tilt": ("angle", (115, 9, 14, 0, 20)),
            "nut_width": ("h", (100, 130, 16, 18)),
            "hole_position": ("position", ((25, 9), (115, 27))),
            "nut_thickness": ("v", (18, 30, 136, 130)),
            "lip_height": ("v", (30, 38, 91, 94)),
            "lip_projection": ("h", (94, 100, 40, 38)),
            "lip_width": ("h", (94, 108, 40, 38)),
            "flex_wall": ("h", (81, 94, 33, 35)),
            "relief_depth": ("v", (30, 35, 89, 94)),
            "side_slot": ("h", (108, 121, 45, 42)),
            "flex_height": ("v", (30, 38, 91, 94)),
            "lip_embed": ("h", (100, 108, 40, 38)),
            "holder_wall": ("h", (81, 100, 16, 18)),
            "seat_width": ("h", (100, 109, 16, 18)),
        },
        preferred=preferred,
    )


def _catalog_scene_keystone(ax, entry):
    ax.add_patch(Rectangle((28, 13), 61, 28, facecolor="#e8dff3", edgecolor=PURPLE, lw=1.0))
    ax.add_patch(Rectangle((39, 19), 39, 16, facecolor=WHITE, edgecolor=INK, lw=0.9))
    ax.add_patch(Rectangle((34, 17), 49, 20, fill=False, edgecolor=ORANGE, lw=0.8, ls="--"))
    ax.add_patch(Rectangle((112, 10), 91, 5, facecolor="#cce0ec", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Rectangle((137, 15), 35, 14, facecolor="#e8dff3", edgecolor=PURPLE, lw=1.0))
    ax.add_patch(Rectangle((143, 29), 23, 15, facecolor="#d9dde1", edgecolor=INK, lw=0.9))
    ax.add_patch(Rectangle((141, 8), 27, 2, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    ax.plot([128, 182], [10, 10], color=ORANGE, lw=1.1)
    name = entry.name
    if "ROTATION" in name:
        preferred = "angle"
    elif "HEIGHT" in name:
        preferred = "socket_height"
    elif "FACE_RECESS_DEPTH" in name:
        preferred = "face_recess"
    elif "INNER_CLEAR_X" in name or "CUTOUT_X" in name:
        preferred = "inner_x"
    elif "INNER_CLEAR_Y" in name or "CUTOUT_Y" in name:
        preferred = "inner_y"
    elif "FACE_POCKET_X" in name:
        preferred = "face_x"
    elif "FACE_POCKET_Y" in name:
        preferred = "face_y"
    elif "INTERNAL_BODY_X" in name:
        preferred = "body_x"
    elif "INTERNAL_BODY_Y" in name:
        preferred = "outer_y"
    elif "_X" in name:
        preferred = "outer_x"
    elif "_Y" in name:
        preferred = "outer_y"
    elif "CENTER_SPACING" in name:
        preferred = "center_spacing"
    elif "INSET" in name or "SEARCH" in name:
        preferred = "socket_position"
    elif "CLEARANCE" in name or "TOLERANCE" in name:
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "KEYSTONE SNAP SOCKET PLAN / FLUSH-FACE SECTION",
        h=(28, 89, 8, 13), v=(10, 44, 211, 203),
        gap=((39, 27), (28, 27)), diameter=(58.5, 27, 8),
        radial=(58.5, 27, 0, 12), angle=(58.5, 27, 14, 0, 25),
        position=((112, 10), (154.5, 29)), area=(58.5, 27),
        anchors={
            "outer_x": ("h", (28, 89, 8, 13)),
            "outer_y": ("v", (13, 41, 96, 89)),
            "inner_x": ("h", (39, 78, 16, 19)),
            "inner_y": ("v", (19, 35, 84, 78)),
            "face_x": ("h", (34, 83, 44, 37)),
            "face_y": ("v", (17, 37, 96, 83)),
            "body_x": ("h", (143, 166, 47, 44)),
            "socket_height": ("v", (10, 44, 211, 203)),
            "face_recess": ("v", (8, 10, 174, 168)),
            "center_spacing": ("h", (58.5, 154.5, 7, 13)),
            "socket_position": ("position", ((112, 10), (154.5, 29))),
        },
        preferred=preferred,
    )


def _catalog_scene_shell(ax, entry):
    outline = [(x + 73, y * 0.36 + 27) for x, y in soft_triangle(92, 72, 0.72, 0.55, 60)]
    ax.add_patch(Polygon(outline, closed=True, facecolor="#edf4f7", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Polygon([(132, 12), (214, 12), (214, 31), (132, 39)], closed=True,
                         facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Polygon([(132, 17), (207, 17), (207, 27), (132, 34)], closed=True,
                         facecolor=WHITE, edgecolor=CYAN, lw=0.8))
    ax.add_patch(Polygon([(139, 38), (158, 45), (179, 38)], closed=True,
                         facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    name = entry.name
    if name == "BODY_WIDTH":
        preferred = "plan_width"
    elif name == "BODY_DEPTH":
        preferred = "plan_depth"
    elif name == "BODY_HEIGHT":
        preferred = "body_height"
    elif "HEIGHT" in name or "THICKNESS" in name or "_Z" in name or "SKIN" in name or "WEB" in name:
        preferred = "section_vertical"
    elif "VISOR" in name and "WIDTH" in name:
        preferred = "visor_width"
    elif "VISOR" in name and ("INSET" in name or "PROJECTION" in name):
        preferred = "visor_depth"
    elif "RADIUS" in name:
        preferred = "radial"
    elif "CLEARANCE" in name:
        preferred = "gap"
    else:
        preferred = None
    return _catalog_scene(
        "ROUNDED-TRIANGULAR HULL PLAN / HOLLOW SHELL SECTION",
        h=(27, 119, 8, 14), v=(12, 39, 222, 214),
        gap=((207, 27), (214, 27)), diameter=(73, 27, 10),
        radial=(27, 27, 0, 12), position=((27, 27), (119, 27)),
        area=(173, 25),
        anchors={
            "plan_width": ("v", (14, 40, 125, 119)),
            "plan_depth": ("h", (27, 119, 8, 14)),
            "body_height": ("v", (12, 39, 222, 214)),
            "section_vertical": ("v", (17, 34, 212, 207)),
            "visor_width": ("h", (139, 179, 48, 45)),
            "visor_depth": ("h", (132, 214, 8, 12)),
        },
        preferred=preferred,
    )


def _catalog_scene_camera_layout(ax, entry):
    outline = [(x + 115, y * 0.28 + 27) for x, y in soft_triangle(188, 105, 0.78, 0.55, 80)]
    ax.add_patch(Polygon(outline, closed=True, facecolor="#edf4f7", edgecolor=BLUE, lw=1.0))
    for angle, cy in ((35, 35), (-35, 19)):
        ax.add_patch(Polygon(rotated_rect(79, cy, 58, 19, angle), closed=True,
                             facecolor="#e1e5e8", edgecolor=INK, lw=0.9))
        rad = math.radians(angle)
        ax.add_patch(Circle((51, cy - 28 * math.sin(rad)), 5,
                            facecolor="#9bc4da", edgecolor=CYAN, lw=0.8))
    ax.add_patch(Circle((93, 19), 2.5, facecolor=WHITE, edgecolor=PURPLE, lw=0.8))
    ax.add_patch(Arc((93, 19), 38, 38, theta1=-12, theta2=12, edgecolor=ORANGE, lw=1.0))
    name = entry.name
    preferred = "angle" if any(token in name for token in ("DEG", "ANGLE", "AZIMUTH")) else (
        "diameter" if "DIAMETER" in name else (
            "v" if "HEIGHT" in name or "_Z" in name or "LIFT" in name else (
                "gap" if "CLEARANCE" in name or "TOLERANCE" in name else None
            )
        )
    )
    return _catalog_scene(
        "DUAL CAMERA AXES / EYE PROJECTION / YAW SWEEP PLAN",
        h=(21, 209, 8, 13), v=(13, 41, 218, 209),
        gap=((105, 27), (119, 27)), diameter=(93, 19, 2.5),
        radial=(93, 19, 2.5, 19), angle=(93, 19, 19, -12, 12),
        position=((115, 27), (51, 35)), area=(80, 27), preferred=preferred,
    )


def _catalog_scene_assembly(ax, entry):
    ax.add_patch(Polygon([(26, 10), (202, 10), (194, 28), (36, 28)], closed=True,
                         facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    _catalog_camera_body(ax, 61, 15, 55, 18, lens=False, alpha=0.9)
    ax.add_patch(Rectangle((128, 15), 48, 16, facecolor="#e8f0f6", edgecolor=GREEN, lw=0.9))
    ax.add_patch(Rectangle((31, 39), 166, 5, facecolor="#edf4f7", edgecolor=BLUE, lw=1.0))
    for x in (48, 181):
        ax.add_patch(FancyArrowPatch((x, 37), (x, 30), arrowstyle="-|>",
                                     mutation_scale=7, color=ORANGE, lw=0.8))
    preferred = "v" if "LIFT" in entry.name else (
        "gap" if "TOLERANCE" in entry.name or "CLEARANCE" in entry.name else None
    )
    return _catalog_scene(
        "EXPLODED CASE LID / CAMERAS / ACOUSTIC CASSETTE",
        h=(26, 202, 7, 10), v=(10, 44, 212, 202),
        gap=((181, 28), (181, 39)), diameter=(48, 34, 3),
        radial=(48, 34, 0, 6), position=((26, 10), (181, 39)),
        area=(152, 23), preferred=preferred,
    )


def _catalog_scene_manufacturing(ax, entry):
    ax.add_patch(Polygon([(28, 11), (199, 11), (190, 39), (38, 39)], closed=True,
                         facecolor="#dce8ef", edgecolor=BLUE, lw=1.0))
    ax.add_patch(Polygon([(38, 16), (190, 16), (183, 34), (45, 34)], closed=True,
                         facecolor=WHITE, edgecolor=CYAN, lw=0.8))
    ax.add_patch(Rectangle((101, 7), 29, 36, facecolor="#f3c7aa", edgecolor=ORANGE,
                           lw=0.9, alpha=0.60, hatch="//"))
    ax.add_patch(Circle((163, 16), 5, facecolor=WHITE, edgecolor=RED, lw=0.8))
    ax.plot([160, 166], [16, 16], color=RED, lw=1.4)
    preferred = "gap" if "OVERLAP" in entry.name or "CLEANUP" in entry.name else None
    return _catalog_scene(
        "FINAL SHELL / BOOLEAN CUTTER / MICRO-BOUNDARY DETAIL",
        h=(101, 130, 7, 11), v=(11, 39, 208, 199),
        gap=((130, 25), (137, 25)), diameter=(163, 16, 5),
        radial=(163, 16, 0, 5), position=((28, 11), (163, 16)),
        area=(115, 25), preferred=preferred,
    )


def _catalog_scene_rear_cables(ax, entry):
    if entry.raw_name.startswith("REAR_CABLE_CLAMP_"):
        name = entry.raw_name.removeprefix("REAR_CABLE_CLAMP_")
        # Give each parameter its physical datum. A top view cannot show bar
        # thickness, blind-pocket depth or the overall flat-head screw length.
        if name in ("THICKNESS", "INSERT_DEPTH", "SCREW_LENGTH"):
            scale, x, seat = 2.0, 110.0, 20.0
            bottom = seat+scale*C["REAR_CABLE_DIAMETER"]
            top = bottom+scale*C["REAR_CABLE_CLAMP_THICKNESS"]
            floor = seat-scale*C["REAR_CABLE_CLAMP_INSERT_DEPTH"]
            tip = top-scale*C["REAR_CABLE_CLAMP_SCREW_LENGTH"]
            bore = scale*C["REAR_CABLE_CLAMP_INSERT_DIAMETER"]/2
            clearance = scale*C["REAR_CABLE_CLAMP_SCREW_CLEARANCE"]/2
            head = scale*C["REAR_CABLE_CLAMP_HEAD_DIAMETER"]/2
            ax.add_patch(Rectangle((60,2),100,seat-2,facecolor=LIGHT,edgecolor=BLUE))
            ax.add_patch(Rectangle((x-bore,floor),2*bore,seat-floor,facecolor=WHITE,edgecolor=BLUE))
            ax.add_patch(Rectangle((60,bottom),100,top-bottom,facecolor="#f0b1ad",edgecolor=BLUE))
            ax.add_patch(Polygon(((x-clearance,bottom),(x+clearance,bottom),
                (x+clearance,top-head+clearance),(x+head,top),
                (x-head,top),(x-clearance,top-head+clearance)),facecolor=WHITE,edgecolor=BLUE))
            ax.add_patch(Rectangle((x-3,tip),6,top-3-tip,facecolor="#b3b8bc",edgecolor=GRAY))
            ax.add_patch(Polygon(((x-3,top-3),(x+3,top-3),(x+6,top),(x-6,top)),facecolor="#b3b8bc",edgecolor=GRAY))
            y0,y1,edge = {"THICKNESS":(bottom,top,160),
                          "INSERT_DEPTH":(floor,seat,x+bore),
                          "SCREW_LENGTH":(tip,top,x+6)}[name]
            return _catalog_scene("CLAMP / BLIND POCKET / SCREW SECTION (NTS)",
                                  preferred="v", v=(y0,y1,180,edge))
        if name in ("INSERT_DIAMETER", "INSERT_LEADIN"):
            pilot, mouth = (C["REAR_CABLE_CLAMP_INSERT_DIAMETER"]*3,
                            C["REAR_CABLE_CLAMP_INSERT_LEADIN"]*3)
            ax.add_patch(Rectangle((70,4),80,36,facecolor=LIGHT,edgecolor=BLUE))
            ax.add_patch(Circle((110,22),mouth,facecolor=WHITE,edgecolor=GRAY))
            ax.add_patch(Circle((110,22),pilot,facecolor=WHITE,edgecolor=BLUE))
            radius = pilot if name == "INSERT_DIAMETER" else mouth
            return _catalog_scene("BASE INSERT POCKET / TOP VIEW (NTS)",
                                  preferred="diameter", diameter=(110,22,radius))
        if name in ("INSET", "DROP"):
            wall, entry_z = 170.0, 30.0
            clamp = wall-2*C["REAR_CABLE_CLAMP_INSET"]
            cable_z = entry_z-2*C["REAR_CABLE_CLAMP_DROP"]
            half = C["REAR_CABLE_CLAMP_DEPTH"]
            ax.add_patch(Rectangle((wall-7,3),7,36,facecolor=LIGHT,edgecolor=BLUE))
            ax.add_patch(Rectangle((clamp-half,cable_z+6),2*half,6,facecolor="#f0b1ad",edgecolor=BLUE))
            ax.plot((clamp-half-6,clamp+half,wall-6,wall+10),
                    (cable_z,cable_z,entry_z,entry_z),color=ORANGE,lw=3)
            if name == "INSET":
                return _catalog_scene("CLAMP SCREW AXIS TO OUTER WALL (NTS)",
                                      preferred="h",h=(clamp,wall,6,cable_z))
            ax.plot((clamp,wall),(cable_z,cable_z),color=GRAY,lw=0.6,ls="--")
            return _catalog_scene("CABLE CENTER DROP AT CLAMP (NTS)",
                                  preferred="v",v=(cable_z,entry_z,190,wall))
        if name == "MIN_JACKET":
            radius = C["REAR_CABLE_CLAMP_MIN_JACKET"]*1.5
            ax.add_patch(Rectangle((70,4),80,20-radius,facecolor=LIGHT,edgecolor=BLUE))
            ax.add_patch(Rectangle((70,24+radius),80,7,facecolor="#f0b1ad",edgecolor=BLUE))
            ax.add_patch(Circle((110,24),radius,facecolor="#f6dcab",edgecolor=ORANGE))
            return _catalog_scene("MINIMUM JACKET / CLAMP SECTION (NTS)",
                                  preferred="diameter",diameter=(110,24,radius))
        scale, center_x, center_y = 2.5, 110.0, 24.0
        width = scale*C["REAR_CABLE_CLAMP_WIDTH"]
        depth = scale*C["REAR_CABLE_CLAMP_DEPTH"]
        pitch = scale*C["REAR_CABLE_CLAMP_SCREW_PITCH"]
        x0,x1,y0,y1 = center_x-width/2,center_x+width/2,center_y-depth/2,center_y+depth/2
        hole_x = center_x-pitch/2
        bore = scale*C["REAR_CABLE_CLAMP_SCREW_CLEARANCE"]/2
        head = scale*C["REAR_CABLE_CLAMP_HEAD_DIAMETER"]/2
        ax.add_patch(Rectangle((x0,y0),width,depth,facecolor="#f0b1ad",edgecolor=BLUE))
        for x in (hole_x,center_x+pitch/2):
            ax.add_patch(Circle((x,center_y),head,fill=False,edgecolor=GRAY))
            ax.add_patch(Circle((x,center_y),bore,facecolor=WHITE,edgecolor=BLUE))
        if name == "WIDTH":
            return _catalog_scene("BAR OUTER WIDTH / TOP VIEW (NTS)",preferred="h",h=(x0,x1,5,y0))
        if name == "DEPTH":
            return _catalog_scene("BAR DEPTH / TOP VIEW (NTS)",preferred="v",v=(y0,y1,155,x1))
        if name == "SCREW_PITCH":
            return _catalog_scene("HOLE CENTER SPACING / TOP VIEW (NTS)",preferred="h",h=(hole_x,center_x+pitch/2,5,center_y))
        radius = {"SCREW_CLEARANCE":bore,"HEAD_DIAMETER":head}[name]
        return _catalog_scene("CLEARANCE / COUNTERSINK TOP VIEW (NTS)",
                              preferred="diameter",diameter=(hole_x,center_y,radius))
    ax.add_patch(Rectangle((30, 10), 165, 28, facecolor=LIGHT, edgecolor=BLUE))
    for x in (92, 125):
        ax.add_patch(Circle((x, 31), 5, facecolor=WHITE, edgecolor=ORANGE))
        ax.add_patch(Rectangle((x-5,31),10,7,facecolor=WHITE,edgecolor="none"))
    ax.plot((30,195),(39,39),color=PURPLE,lw=3)
    ax.text(48,24,"REAR",fontsize=7,color=BLUE)
    return _catalog_scene(
        "TWO DROP-IN CABLE ENTRIES / CLOSED LID (NTS)",
        h=(92,125,5,10), v=(10,38,205,195),
        gap=((92,31),(97,31)), diameter=(92,31,5),
        position=((30,10),(92,31)), preferred=None,
    )


def _catalog_scene_rear_battery(ax, entry):
    ax.add_patch(Rectangle((35, 13), 135, 26, facecolor="#e1e5e8", edgecolor=INK))
    for y in (10,42):
        ax.plot([32,174],[y,y],color=BLUE,lw=3)
    for x in (32,170):
        for y in (13,36):
            ax.add_patch(Rectangle((x,y),4,3,facecolor=BLUE,edgecolor=BLUE))
    ax.add_patch(Rectangle((92, 9), 16, 34, facecolor="#ccd3dc", edgecolor=PURPLE, lw=1.2))
    for y in (11, 41):
        ax.add_patch(Circle((100, y), 2, facecolor=WHITE, edgecolor=PURPLE))
    ax.add_patch(Rectangle((174, 14), 35, 23, facecolor="#e5f2e9", edgecolor=GREEN, ls="--"))
    ax.text(192, 26, "USB", ha="center", fontsize=6, color=GREEN)
    preferred = "v" if any(token in entry.name for token in ("HEIGHT", "FLOOR")) else None
    return _catalog_scene(
        "UPRIGHT BATTERY / USB SPACE / TWO-SCREW BAR (NTS)",
        h=(35, 170, 6, 13), v=(13, 39, 22, 35),
        gap=((174, 26), (209, 26)), preferred=preferred,
    )


CATALOG_SCENE_DRAWERS = {
    "rear_cables": _catalog_scene_rear_cables,
    "rear_battery": _catalog_scene_rear_battery,
    "mission1": _catalog_scene_mission1,
    "rear_taper": _catalog_scene_rear_taper,
    "eye": _catalog_scene_eye,
    "front_stops": _catalog_scene_front_stops,
    "brackets": _catalog_scene_brackets,
    "cradle_cooling": _catalog_scene_cradle,
    "lid_fasteners": _catalog_scene_lid_fasteners,
    "carrier": _catalog_scene_carrier,
    "worm": _catalog_scene_worm,
    "idler": _catalog_scene_idler,
    "gear_mesh": _catalog_scene_gear_mesh,
    "acoustic": _catalog_scene_acoustic,
    "rear_fans": _catalog_scene_rear_fans,
    "bottom_mount": _catalog_scene_bottom_mount,
    "keystone": _catalog_scene_keystone,
    "shell": _catalog_scene_shell,
    "camera_layout": _catalog_scene_camera_layout,
    "assembly": _catalog_scene_assembly,
    "manufacturing": _catalog_scene_manufacturing,
    "misc": _catalog_scene_shell,
}


def _catalog_dimension_mode(entry, scene):
    if scene.get("preferred"):
        return scene["preferred"]
    if entry.kind == "angular dimension":
        return "angle"
    if entry.kind == "diameter / bore":
        return "diameter"
    if entry.kind == "radial dimension":
        return "radial"
    if entry.kind in ("fit / clearance", "annular web"):
        return "gap"
    if entry.kind in ("counterbore depth", "counterbore floor", "section / vertical"):
        return "v"
    if entry.kind in ("coordinate position", "multi-axis dimensions", "loft/profile coordinates"):
        return "position"
    if entry.kind in ("area dimension", "volume dimension"):
        return "area"
    if entry.kind == "pitch / module":
        return "gap"
    if entry.kind == "offset / position" and any(
        token in entry.name
        for token in ("HEIGHT", "_Z", "THICKNESS", "FLOOR", "LIFT", "EMBED")
    ):
        return "v"
    return "h"


def _catalog_draw_measurement(ax, entry, scene):
    mode = _catalog_dimension_mode(entry, scene)
    anchor = scene.get("anchors", {}).get(mode)
    if anchor is None:
        draw_mode = mode
        measurement = scene[mode]
    else:
        draw_mode, measurement = anchor
    color = {
        "angle": ORANGE,
        "diameter": RED,
        "radial": PURPLE,
        "gap": GREEN,
        "v": ORANGE,
        "position": CYAN,
        "area": GREEN,
    }.get(draw_mode, BLUE)

    if draw_mode == "h":
        x1, x2, y, object_y = measurement
        ax.plot([x1, x1], [object_y, y], color=color, lw=0.65)
        ax.plot([x2, x2], [object_y, y], color=color, lw=0.65)
        _catalog_arrow(ax, (x1, y), (x2, y), color)
    elif draw_mode == "v":
        y1, y2, x, object_x = measurement
        ax.plot([object_x, x], [y1, y1], color=color, lw=0.65)
        ax.plot([object_x, x], [y2, y2], color=color, lw=0.65)
        _catalog_arrow(ax, (x, y1), (x, y2), color)
    elif draw_mode == "gap":
        p1, p2 = measurement
        _catalog_arrow(ax, p1, p2, color, scale=7)
        ax.add_patch(Circle(p1, 0.8, facecolor=color, edgecolor="none", zorder=9))
        ax.add_patch(Circle(p2, 0.8, facecolor=color, edgecolor="none", zorder=9))
    elif draw_mode == "diameter":
        cx, cy, radius = measurement
        centerline(ax, (cx - radius - 3, cy), (cx + radius + 3, cy))
        _catalog_arrow(ax, (cx - radius, cy), (cx + radius, cy), color, scale=7)
    elif draw_mode == "radial":
        cx, cy, inner_radius, outer_radius = measurement
        angle = math.radians(35)
        p1 = (cx + inner_radius * math.cos(angle), cy + inner_radius * math.sin(angle))
        p2 = (cx + outer_radius * math.cos(angle), cy + outer_radius * math.sin(angle))
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=7,
                                     color=color, lw=0.9, zorder=9))
        ax.add_patch(Circle((cx, cy), 0.8, facecolor=color, edgecolor="none", zorder=9))
    elif draw_mode == "angle":
        cx, cy, radius, theta1, theta2 = measurement
        ax.add_patch(Arc((cx, cy), 2 * radius, 2 * radius,
                         theta1=theta1, theta2=theta2, edgecolor=color, lw=1.3, zorder=9))
        for theta in (theta1, theta2):
            radians = math.radians(theta)
            ax.plot([cx, cx + radius * math.cos(radians)],
                    [cy, cy + radius * math.sin(radians)], color=color, lw=0.7, zorder=8)
    elif draw_mode == "position":
        datum, target = measurement
        ax.plot([datum[0], target[0]], [datum[1], datum[1]], color=color, lw=0.7, ls="--")
        ax.plot([target[0], target[0]], [datum[1], target[1]], color=color, lw=0.7, ls="--")
        ax.add_patch(FancyArrowPatch(datum, target, arrowstyle="-|>", mutation_scale=7,
                                     color=color, lw=0.9, zorder=9))
        ax.add_patch(Circle(target, 1.1, facecolor=color, edgecolor=WHITE, lw=0.4, zorder=10))
        ax.text(datum[0], datum[1] - 1.5, "DATUM", ha="center", va="top",
                fontsize=4.2, color=GRAY)
    else:
        point = measurement
        ax.add_patch(Circle(point, 4.5, fill=False, edgecolor=color, lw=1.0, hatch="//"))
        ax.plot([point[0], CATALOG_CENTER_X], [point[1] - 4.5, 6.0],
                color=color, lw=0.7, zorder=8)

    _catalog_label(ax, entry, color=color)


def draw_dimension_glyph(ax, entry: DimensionEntry):
    """Draw an exact dimension on a feature-specific part or assembly view."""
    ax.set_xlim(0, CATALOG_X_MAX)
    ax.set_ylim(0, CATALOG_Y_MAX)
    ax.set_aspect("equal", adjustable="box")
    drawer = CATALOG_SCENE_DRAWERS.get(entry.feature_key)
    if drawer is None:
        raise RuntimeError(f"No catalog scene renderer for feature {entry.feature_key}")
    scene = drawer(ax, entry)
    ax.text(CATALOG_CENTER_X, 45.0, scene["title"], ha="center", va="center",
            fontsize=5.7, weight="bold", color=GRAY,
            bbox=dict(facecolor=WHITE, edgecolor="none", pad=0.7, alpha=0.88), zorder=18)
    _catalog_draw_measurement(ax, entry, scene)


def dimension_card(fig, rect, entry: DimensionEntry):
    if entry.identity in DRAWN_DIMENSION_IDENTITIES:
        raise RuntimeError(f"Duplicate dimension drawing emitted for {entry.identity}")
    DRAWN_DIMENSION_IDENTITIES.add(entry.identity)
    ax = fig.add_axes(rect)
    ax.set_facecolor("#fbfdfe")
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(GRID)
        spine.set_linewidth(0.8)
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
    draw_dimension_glyph(ax, entry)
    ax.text(0.018, 0.965, f"{entry.source_file}:{entry.source_line}",
            transform=ax.transAxes, ha="left", va="top", fontsize=6.2, color=GRAY,
            bbox=dict(fc=WHITE, ec="none", pad=0.6, alpha=0.92), zorder=30)
    ax.text(0.982, 0.965, entry.kind.upper(), transform=ax.transAxes,
            ha="right", va="top", fontsize=6.2, weight="bold", color=GRAY,
            bbox=dict(fc=WHITE, ec="none", pad=0.6, alpha=0.92), zorder=30)


def page_dimension_catalog(pdf):
    card_rects = (
        (0.065, 0.625, 0.87, 0.245),
        (0.065, 0.365, 0.87, 0.245),
        (0.065, 0.105, 0.87, 0.245),
    )
    for section in FEATURE_SECTIONS:
        page_count = math.ceil(len(section.entries) / CATALOG_CARDS_PER_PAGE)
        for page_offset in range(page_count):
            expected_page = section.first_page + page_offset
            if CURRENT_SHEET + 1 != expected_page:
                raise RuntimeError(
                    f"Catalog plan drift before {section.key}: expected page {expected_page}, "
                    f"next runtime page is {CURRENT_SHEET + 1}"
                )
            fig = new_sheet(None, f"DIMENSION CATALOG — {section.title.upper()}",
                            f"Feature sheet {page_offset + 1}/{page_count} • exact variable names • feature-specific part views • NTS")
            start = page_offset * CATALOG_CARDS_PER_PAGE
            chunk = section.entries[start:start + CATALOG_CARDS_PER_PAGE]
            for rect, entry in zip(card_rects, chunk):
                dimension_card(fig, rect, entry)
            fig.text(0.065, 0.093,
                     f"{section.description}  Catalog coverage: {len(section.entries)} variables on sheets "
                     f"{page_range_text(section.first_page, section.last_page)}.",
                     fontsize=6.2, color=GRAY)
            pdf.savefig(fig)
            plt.close(fig)


def page_variable_index(pdf):
    entries = sorted(DIMENSION_ENTRIES, key=lambda item: (item.name, item.source_file))
    for page_offset in range(ALPHABETICAL_INDEX_PAGE_COUNT):
        expected_page = ALPHABETICAL_INDEX_FIRST_PAGE + page_offset
        if CURRENT_SHEET + 1 != expected_page:
            raise RuntimeError(f"Index plan drift: expected page {expected_page}")
        fig = new_sheet(None, "ALPHABETICAL DIMENSION VARIABLE INDEX",
                        f"Part {page_offset + 1}/{ALPHABETICAL_INDEX_PAGE_COUNT} • exact variable → catalog sheet • source and dimension type")
        chunk = entries[
            page_offset * INDEX_ENTRIES_PER_PAGE:
            (page_offset + 1) * INDEX_ENTRIES_PER_PAGE
        ]
        for row, entry in enumerate(chunk):
            if entry.identity in INDEXED_DIMENSION_IDENTITIES:
                raise RuntimeError(f"Duplicate index row emitted for {entry.identity}")
            INDEXED_DIMENSION_IDENTITIES.add(entry.identity)
            y = 0.855 - row * 0.0475
            fig.text(0.075, y, entry.name, fontsize=8.0, color=BLUE,
                     weight="bold", ha="left", va="center")
            fig.text(0.925, y, f"p.{DIMENSION_PAGE_BY_IDENTITY[entry.identity]}",
                     fontsize=7.2, color=INK, weight="bold", ha="right", va="center")
            feature_title = next(section.title for section in FEATURE_SECTIONS
                                 if section.key == entry.feature_key)
            detail = f"{feature_title} • {entry.kind} • {entry.source_file}:{entry.source_line}"
            fig.text(0.075, y - 0.012, textwrap.shorten(detail, width=150, placeholder="…"),
                     fontsize=6.0, color=GRAY, ha="left", va="top")
            fig.add_artist(plt.Line2D([0.075, 0.925], [y - 0.020, y - 0.020],
                                      color=GRID, lw=0.4))
        pdf.savefig(fig)
        plt.close(fig)


def page_coverage_report(pdf):
    if CURRENT_SHEET + 1 != COVERAGE_REPORT_PAGE:
        raise RuntimeError(f"Coverage-plan drift: expected page {COVERAGE_REPORT_PAGE}")
    fig = new_sheet(None, "DIMENSION COVERAGE & CLASSIFICATION REPORT",
                    "Generated proof that every measurable dimensional CONFIG value has an engineering drawing and index entry")

    drawn = frozenset(DRAWN_DIMENSION_IDENTITIES)
    indexed = frozenset(INDEXED_DIMENSION_IDENTITIES)
    missing_drawings = sorted(DIMENSION_IDENTITIES - drawn)
    unexpected_drawings = sorted(drawn - DIMENSION_IDENTITIES)
    missing_index = sorted(DIMENSION_IDENTITIES - indexed)
    unexpected_index = sorted(indexed - DIMENSION_IDENTITIES)
    if missing_drawings or unexpected_drawings or missing_index or unexpected_index:
        raise RuntimeError(
            f"Coverage failure: missing drawings={missing_drawings}, "
            f"unexpected drawings={unexpected_drawings}, missing index={missing_index}, "
            f"unexpected index={unexpected_index}"
        )

    cards = (
        (0.075, "MEASURABLE CONFIG DIMENSIONS", str(len(DIMENSION_ENTRIES)), BLUE),
        (0.305, "ENGINEERING DRAWINGS", f"{len(drawn)}/{len(DIMENSION_ENTRIES)}", GREEN),
        (0.535, "ALPHABETICAL INDEX", f"{len(indexed)}/{len(DIMENSION_ENTRIES)}", PURPLE),
        (0.765, "MISSING", "0", ORANGE),
    )
    for x, label, value, color in cards:
        ax = fig.add_axes([x, 0.705, 0.19, 0.15])
        ax.axis("off")
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02,rounding_size=0.04",
                                    transform=ax.transAxes, facecolor="#fbfdfe", edgecolor=color, lw=1.2))
        ax.text(0.5, 0.70, value, transform=ax.transAxes, ha="center", va="center",
                fontsize=19, weight="bold", color=color)
        ax.text(0.5, 0.24, label, transform=ax.transAxes, ha="center", va="center",
                fontsize=5.2, weight="bold", color=INK)

    note_box(fig, [0.075, 0.465, 0.41, 0.19], "CLASSIFICATION POLICY", [
        "Included: every top-level static numeric scalar/tuple plus explicitly classified None-default dimensional overrides in both Python configuration sources.",
        "Excluded as non-dimensional: booleans/strings, colors, counts, indices, tooth/start counts, sampling steps, ratios, fractions, scales, factors and iteration controls.",
        "A conservative default treats every other numeric configuration value as a physical dimension, including solver ranges, fit probes and manufacturing tolerances.",
        "Derived runtime aliases are represented by their controlling source variables; the source filename beside each exact variable name disambiguates duplicates.",
    ], BLUE)

    discrete_count = sum(
        reason.startswith("dimensionless/discrete")
        for reason in EXCLUDED_NUMERIC_CONFIG.values()
    )
    explicitly_named_count = len(EXCLUDED_NUMERIC_CONFIG) - discrete_count
    note_box(fig, [0.515, 0.465, 0.41, 0.19], "NON-DIMENSIONAL NUMERIC EXCLUSIONS", [
        f"Explicitly classified numeric settings: {len(EXCLUDED_NUMERIC_CONFIG)}",
        f"Dimensionless/discrete controls: {discrete_count}",
        f"Explicitly named non-dimensional/non-geometric controls: {explicitly_named_count}",
        "Excluded name tokens: " + ", ".join(NON_DIMENSION_TOKENS),
        "Unsupported uppercase assignments abort generation unless explicitly classified as runtime-derived aliases.",
    ], PURPLE)

    feature_lines = [
        f"{section.title}: {len(section.entries)} variables / sheets {page_range_text(section.first_page, section.last_page)}"
        for section in FEATURE_SECTIONS
    ]
    half = math.ceil(len(feature_lines) / 2)
    note_box(fig, [0.075, 0.145, 0.41, 0.27], "FEATURE OWNERSHIP — A", feature_lines[:half], GREEN)
    note_box(fig, [0.515, 0.145, 0.41, 0.27], "FEATURE OWNERSHIP — B", feature_lines[half:], GREEN)
    fig.text(0.075, 0.112,
             "Generation aborts on duplicate source/name identities, parser omissions, missing feature ownership, catalog page drift, missing drawing coverage or missing index coverage.",
             fontsize=6.0, color=GRAY)
    pdf.savefig(fig)
    plt.close(fig)


def page_cover(pdf):
    fig = new_sheet(1, "CONFIGURATION DIMENSION GUIDE",
                    "Parametric hockeymon_small_camera_case for two GoPro MISSION 1 cameras")
    ax = fig.add_axes([0.075, 0.18, 0.55, 0.67])
    ax.axis("off")
    setup(ax, -145, 145, -115, 115)
    outline = soft_triangle(220, 175, 0.75, 0.55)
    ax.add_patch(Polygon(outline, closed=True, facecolor="#e8f2f8", edgecolor=BLUE, lw=2.0))
    # Direct eye mouths and axes at the camera-side nose.
    for sign in (-1, 1):
        cy = sign * 31
        ax.add_patch(FancyBboxPatch((-126, cy - 24), 17, 48,
                                    boxstyle="round,pad=0,rounding_size=6",
                                    facecolor=WHITE, edgecolor=ORANGE, lw=2.0))
        ax.plot([-118, -55], [cy, cy + sign * 44], color=ORANGE, lw=1.1, ls="--")
    # Rear fan stations.
    for cy in (-50, 50):
        ax.add_patch(Rectangle((86, cy - 22.5), 16, 45, facecolor="#dcebdd",
                               edgecolor=GREEN, lw=1.5))
        ax.add_patch(Circle((94, cy), 12, facecolor="none", edgecolor=GREEN, lw=1.2))
    # Lid line and fasteners.
    ax.plot([p[0] for p in outline] + [outline[0][0]],
            [p[1] for p in outline] + [outline[0][1]], color=INK, lw=0.55, ls="--")
    for x, y in ((-25, -72), (-25, 72), (55, -65), (55, 65)):
        ax.add_patch(Circle((x, y), 4.4, facecolor=WHITE, edgecolor=PURPLE, lw=1.2))
        ax.add_patch(Circle((x, y), 1.5, facecolor=PURPLE, edgecolor="none"))
    ax.text(-137, -105, "CAMERA SIDE / FRONT", color=ORANGE, fontsize=8, weight="bold")
    ax.text(68, -105, "FAN SIDE / REAR", color=GREEN, fontsize=8, weight="bold")
    centerline(ax, (-140, 0), (135, 0))

    fig.text(0.655, 0.812, "EXHAUSTIVE DRAWING SET", fontsize=11, weight="bold", color=INK)
    scope_rows = (
        (str(len(DIMENSION_ENTRIES)), "measurable CONFIG dimensions"),
        (str(len(FEATURE_SECTIONS)), "feature-based catalog sections"),
        (str(TOTAL_SHEETS), "total engineering sheets"),
        ("0", "unmapped dimensional variables"),
    )
    y = 0.765
    for value, label in scope_rows:
        fig.text(0.658, y, value, fontsize=12, color=BLUE, weight="bold")
        fig.text(0.725, y + 0.002, label, fontsize=7.5, color=INK)
        y -= 0.060

    fig.text(0.655, 0.515, "DOCUMENT NAVIGATION", fontsize=8.8, weight="bold", color=INK)
    navigation = (
        (f"2–{1 + TOC_PAGE_COUNT}", "structured table of contents"),
        (page_range_text(CURATED_DRAWING_FIRST_PAGE, CURATED_DRAWING_LAST_PAGE),
         "large curated assembly drawings"),
        (page_range_text(QUICK_REFERENCE_FIRST_PAGE, QUICK_REFERENCE_LAST_PAGE),
         "major-parameter quick reference"),
        (page_range_text(FEATURE_SECTIONS[0].first_page, FEATURE_SECTIONS[-1].last_page),
         "complete feature dimension catalog"),
        (page_range_text(ALPHABETICAL_INDEX_FIRST_PAGE, ALPHABETICAL_INDEX_LAST_PAGE),
         "alphabetical variable index"),
        (str(COVERAGE_REPORT_PAGE), "coverage/classification proof"),
    )
    y = 0.475
    for pages, label in navigation:
        fig.text(0.658, y, pages, fontsize=7.0, color=WHITE, weight="bold",
                 bbox=dict(boxstyle="round,pad=0.23", fc=BLUE, ec=BLUE))
        fig.text(0.720, y, label, fontsize=7.1, color=INK)
        y -= 0.047

    note_box(fig, [0.65, 0.105, 0.275, 0.125], "HOW TO USE",
             ["Callouts use exact Python variable names.",
              "Navigate by TOC feature or alphabetical index.",
              "Views are NTS; generation fails on missing drawing or index coverage."], BLUE)
    pdf.savefig(fig)
    plt.close(fig)


def page_body(pdf):
    fig = new_sheet(2, "SHELL, FOOTPRINT & REAR TAPER",
                    "X runs camera-side (-X) to fan-side (+X); Y is transverse width; Z is height")
    ax = panel(fig, [0.065, 0.48, 0.56, 0.39], "ROUNDED-TRIANGULAR FOOTPRINT", "TOP")
    depth = float(val("BODY_DEPTH", 233.661))
    width = float(val("BODY_WIDTH", 180.0))
    scale = float(val("REAR_WIDTH_TAPER_SCALE", 0.75))
    start = float(val("REAR_WIDTH_TAPER_START_FRACTION", 0.55))
    base = soft_triangle(depth, width, 1.0, start)
    tapered = soft_triangle(depth, width, scale, start)
    ax.add_patch(Polygon(base, closed=True, facecolor="none", edgecolor=GRAY, lw=0.9, ls="--"))
    ax.add_patch(Polygon(tapered, closed=True, facecolor="#e6f1f7", edgecolor=BLUE, lw=1.6))
    xstart = -depth / 2 + start * depth
    centerline(ax, (-depth / 2 - 12, 0), (depth / 2 + 12, 0))
    ax.plot([xstart, xstart], [-width / 2 - 5, width / 2 + 5], color=ORANGE, lw=1.0, ls="--")
    dim_h(ax, -depth / 2, depth / 2, -width / 2 - 20, -width / 2, "BODY_DEPTH")
    dim_v(ax, -width / 2, width / 2, -depth / 2 - 20, -depth / 2,
          "BODY_WIDTH")
    dim_h(ax, -depth / 2, xstart, width / 2 - 20, width / 2,
          "REAR_WIDTH_TAPER_START_FRACTION", ORANGE)
    leader(ax, (depth / 2 - 6, scale * width * 0.42), (depth * 0.18, width * 0.57),
           "REAR_WIDTH_TAPER_SCALE", GREEN)
    leader(ax, (-depth * 0.28, width * 0.30), (-depth * 0.05, width * 0.27),
           "FOOTPRINT_TRIANGULARITY", PURPLE)
    setup(ax, -depth / 2 - 32, depth / 2 + 32, -width / 2 - 30, width / 2 + 30)

    ax2 = panel(fig, [0.65, 0.48, 0.285, 0.39], "ROOF / HEIGHT TAPER", "SIDE")
    h = float(val("BODY_HEIGHT", 72.653))
    base_h = float(val("BASE_HEIGHT", 68.0))
    reduce = float(val("REAR_HEIGHT_REDUCTION", 10.0))
    hs = float(val("REAR_HEIGHT_TAPER_START_FRACTION", 0.88))
    knee = -depth / 2 + hs * depth
    ax2.add_patch(Polygon([(-depth/2, 0), (depth/2, 0), (depth/2, h-reduce),
                           (knee, h), (-depth/2, h)], closed=True,
                          facecolor="#e6f1f7", edgecolor=BLUE, lw=1.5))
    ax2.plot([-depth/2, depth/2], [base_h, base_h-reduce], color=GREEN, lw=1.0, ls="--")
    ax2.plot([knee, knee], [0, h+5], color=ORANGE, lw=1.0, ls="--")
    dim_v(ax2, 0, h, -depth/2-38, -depth/2, "BODY_HEIGHT")
    dim_v(ax2, base_h, h, -depth/2-10, -depth/2, "LID_THICKNESS")
    dim_v(ax2, h-reduce, h, depth/2+16, depth/2, "REAR_HEIGHT_REDUCTION", ORANGE)
    dim_h(ax2, -depth/2, knee, h+14, h, "REAR_HEIGHT_TAPER_START_FRACTION", ORANGE)
    leader(ax2, (depth/2-5, 12), (depth*0.42, 23),
           "REAR_HEIGHT_TAPER_ANCHOR_Z", GREEN, "right")
    setup(ax2, -depth/2-50, depth/2+35, -8, h+23)

    note_box(fig, [0.065, 0.275, 0.275, 0.145], "SOLVER BEHAVIOR",
             ["REAR_TAPER_SOLVER selects the solver mode",
              f"protected margin = {mm('REAR_TAPER_PROTECTED_MARGIN',4)}",
              f"minimum taper run = {mm('REAR_TAPER_MIN_RUN',30)}",
              f"maximum roof slope = {deg('REAR_TAPER_MAX_SLOPE_DEG',18)}"], ORANGE)
    note_box(fig, [0.355, 0.275, 0.275, 0.145], "BOTTOM EDGE LOFT",
             ["BODY_SECTIONS controls the (Z, XY scale) loft stations.",
              "Edit its tuple entries in the CONFIG block.",
              "BASE_HEIGHT identifies the full-scale upper base station.",
              f"wall = {mm('BODY_WALL_THICKNESS',3.2)}; floor = {mm('BOTTOM_THICKNESS',3.2)}"], PURPLE)
    note_box(fig, [0.65, 0.275, 0.285, 0.145], "IMPORTANT",
             ["Taper starts behind protected camera and hardware envelopes.",
              "The solver may clamp requests and reports requested/resolved values.",
              "Adjust REAR_HEIGHT_REDUCTION for roof taper.",
              "Screw islands remain locally horizontal."], GREEN)
    pdf.savefig(fig)
    plt.close(fig)


def configured_rear_fan_centers():
    """Resolve the same explicit, symmetric or automatic stations as the model."""
    centers = C["REAR_FAN_CENTER_TANGENTS"]
    if centers is not None:
        return tuple(float(center) for center in centers)
    offset = C["REAR_FAN_CENTERLINE_OFFSET"]
    if offset is None:
        offset = (C["REAR_FAN_PAD_SIZE"] + C["REAR_FAN_PAD_GAP"])/2
    return (-float(offset), float(offset))


def page_external_power(pdf):
    fig = new_sheet(None, "EXTERNAL BATTERY / TWO REAR CABLE ENTRIES",
                    "Default compact configuration: continuous USB-C cables; remove lid to lay in the jackets")
    ax = panel(fig, [0.065,0.43,0.56,0.43], "REAR WALL WITH LID SEATED", "REAR (+X), NTS")
    height = C["BASE_HEIGHT"]
    radius = C["REAR_CABLE_DIAMETER"]/2 + C["REAR_CABLE_RADIAL_CLEARANCE"]
    spacing = C["REAR_CABLE_CENTER_SPACING"]
    ax.add_patch(Rectangle((-85,0),170,height,facecolor=LIGHT,edgecolor=BLUE,lw=2))
    ax.add_patch(Rectangle((-85,height),170,C["LID_THICKNESS"],facecolor="#e8def0",edgecolor=PURPLE))
    for sign in (-1,1):
        y = sign*spacing/2
        ax.add_patch(Circle((y,height-radius),radius,facecolor=WHITE,edgecolor=ORANGE))
        ax.add_patch(Rectangle((y-radius,height-radius),2*radius,radius,facecolor=WHITE,edgecolor="none"))
    for fan_y in configured_rear_fan_centers():
        ax.add_patch(Circle((fan_y,C["REAR_FAN_CENTER_Z"]),
                            C["REAR_FAN_AIR_OPENING_DIAMETER"]/2,facecolor=WHITE,edgecolor=GREEN))
    dim_h(ax,-spacing/2,spacing/2,height+16,height,"REAR_CABLE_CENTER_SPACING",ORANGE)
    setup(ax,-100,100,-12,height+30)
    ax2 = panel(fig,[0.65,0.43,0.285,0.43],"REUSABLE M3 CLAMP","SECTION, NTS")
    ax2.add_patch(Rectangle((30,0),C["BODY_WALL_THICKNESS"],height,facecolor=LIGHT,edgecolor=BLUE))
    ax2.add_patch(Rectangle((-8,height),43,C["LID_THICKNESS"],facecolor="#e8def0",edgecolor=PURPLE))
    low = height-radius-C["REAR_CABLE_CLAMP_DROP"]
    ax2.plot((0,8,30,48),(low,low,height-radius,height-radius),color=ORANGE,lw=5)
    ax2.add_patch(Polygon(((0,low-11),(30,low-41),(30,low-3),(0,low-3)),
                           facecolor=LIGHT,edgecolor=BLUE))
    ax2.add_patch(Rectangle((0,low+3),10,C["REAR_CABLE_CLAMP_THICKNESS"],facecolor="#e74b4b",edgecolor=BLUE))
    ax2.plot((5,5),(low+6,low-6),color=GRAY,lw=2,ls="--")
    ax2.text(-6,height-30,"One bar per cable\n2 x M3 flat heads\nHeat-set inserts",fontsize=7,color=BLUE)
    ax2.text(36,20,"OUTSIDE",fontsize=6,rotation=90,color=GRAY)
    setup(ax2,-12,55,0,height+18)
    note_box(fig,[0.065,0.16,0.42,0.20],"POWER AND SERVICE",[
        "Battery is external; no battery cradle or retaining bar is printed.",
        f"Two jacket entries: {2*radius:g} mm wide for cables up to {C['REAR_CABLE_DIAMETER']:g} mm diameter.",
        f"Centers {spacing:g} mm apart; clamps {C['REAR_CABLE_CLAMP_INSET']:g} mm inward of the outer wall.",
        "Open lid; seat 4-6 mm jackets and gently tighten separate M3 clamp bars.",
        "Leave a service loop for the adjustable camera; keep leads clear of fans and gears.",
        "Fan wiring and any splitters need a hardware-specific fit check; no third cable entry is modeled.",
    ],ORANGE)
    note_box(fig,[0.515,0.16,0.42,0.20],"COMPACT ENCLOSURE",[
        f"Rear shell is trimmed at X={C['COMPACT_REAR_WALL_X']:g} mm.",
        f"Base height {height:g} mm; closed body height {C['BODY_HEIGHT']:g} mm.",
        "Camera-side shell, cartridge, gears and worm shaft exit retain their datums.",
        "Bottom bolt seat and captive nut remain integrated in the base.",
        "Reprint the matching base and lid. Other configuration catalog pages include optional legacy parts.",
    ],BLUE)
    pdf.savefig(fig); plt.close(fig)


def page_rear_battery(pdf):
    if not C["REAR_BATTERY_SLOT_ENABLED"]:
        return page_external_power(pdf)
    fig = new_sheet(None, "INTERNAL REAR BATTERY BAY",
                    f"{C['REAR_BATTERY_THICKNESS']:g} x {C['REAR_BATTERY_WIDTH']:g} x "
                    f"{C['REAR_BATTERY_LENGTH']:g} mm pack lying flat inside the case; two-screw bar crosses X")
    length = C["REAR_BATTERY_LENGTH"]
    width = C["REAR_BATTERY_WIDTH"]
    height = C["REAR_BATTERY_THICKNESS"]
    fit = C["REAR_BATTERY_FIT_CLEARANCE"]
    seat = C["REAR_BATTERY_FLOOR_THICKNESS"]
    usb = C["REAR_BATTERY_USB_CLEARANCE"]
    post = C["REAR_BATTERY_BRACKET_POST_DIAMETER"]
    bar_w = C["REAR_BATTERY_BRACKET_WIDTH"]
    bar_t = C["REAR_BATTERY_BRACKET_THICKNESS"]
    slot_w = width+2*fit
    bar_length = slot_w+2*post
    pack_y0, pack_y1 = -length/2, length/2
    ax = panel(fig, [0.065,0.43,0.56,0.43], "FLAT PACK AND USB SPACE", "TOP (+Z), NTS")
    # Horizontal drawing coordinates are global Y; vertical coordinates are
    # local X from the cradle opening. The retaining bar therefore crosses X.
    ax.add_patch(Rectangle((pack_y0-usb-8,-post-8),length+2*usb+16,bar_length+16,facecolor="#e6f1f7",edgecolor=BLUE,lw=2))
    ax.add_patch(Rectangle((pack_y0,fit),length,width,facecolor="#e1e5e8",edgecolor=INK))
    ax.add_patch(Rectangle((-bar_w/2,-post),bar_w,bar_length,facecolor="#ccd3dc",edgecolor=PURPLE))
    for y in (-post/2,slot_w+post/2):
        ax.add_patch(Circle((0,y),C["REAR_BATTERY_BRACKET_SCREW_HOLE_DIAMETER"]/2,facecolor=WHITE,edgecolor=PURPLE))
    ax.add_patch(Rectangle((pack_y1,fit),usb,width,facecolor="#e5f2e9",edgecolor=GREEN,ls="--"))
    for x in (pack_y0-fit-C["REAR_BATTERY_END_STOP_THICKNESS"],pack_y1+fit):
        for y in (fit,fit+width-C["REAR_BATTERY_END_STOP_WIDTH"]):
            ax.add_patch(Rectangle((x,y),C["REAR_BATTERY_END_STOP_THICKNESS"],C["REAR_BATTERY_END_STOP_WIDTH"],facecolor=BLUE,edgecolor=BLUE))
    ax.text(pack_y0-usb/2,slot_w/2,"Matching\nempty bay",ha="center",va="center",fontsize=6,color=BLUE)
    centerline(ax, (0,-post-8), (0,slot_w+post+10))
    ax.text(0,slot_w+post+12,"Y=0: pack + bottom mount",ha="center",fontsize=6,color=PURPLE)
    ax.text(pack_y1+usb/2,slot_w/2,"USB +Y\nplugs + bend",ha="center",va="center",fontsize=6.5,color=GREEN)
    dim_h(ax,pack_y0,pack_y1,-post-20,-post-8,"REAR_BATTERY_LENGTH")
    dim_h(ax,pack_y1,pack_y1+usb,slot_w+post+18,slot_w+post+8,"",GREEN)
    ax.text(pack_y1+usb,slot_w+post+22,"REAR_BATTERY_USB_CLEARANCE",ha="right",va="bottom",fontsize=7,color=GREEN)
    ax.text(pack_y1+usb/2,slot_w+post+13,f"{usb:g} mm",ha="center",va="top",fontsize=6,color=GREEN)
    dim_v(ax,fit,fit+width,pack_y0-usb-21,pack_y0-usb-8,"REAR_BATTERY_WIDTH")
    ax.text(0,-post-29,f"Y = {pack_y0:g} to +{pack_y1:g} mm; X runs upward",ha="center",fontsize=6,color=GRAY)
    setup(ax,pack_y0-usb-34,pack_y1+usb+20,-post-38,slot_w+post+48)
    ax2 = panel(fig,[0.65,0.43,0.285,0.43],"PACK AND HOLD-DOWN BAR","END (+Y), NTS")
    case_left = -post-8
    case_right = slot_w+post+8
    ax2.add_patch(Rectangle((case_left,0),case_right-case_left,C["BODY_HEIGHT"],facecolor="#e6f1f7",edgecolor=BLUE,lw=1.5))
    ax2.add_patch(Rectangle((case_left+C["BODY_WALL_THICKNESS"],C["BOTTOM_THICKNESS"]),
                            case_right-case_left-2*C["BODY_WALL_THICKNESS"],C["BASE_HEIGHT"]-C["BOTTOM_THICKNESS"],
                            facecolor=WHITE,edgecolor=BLUE))
    ax2.add_patch(Rectangle((0,0),slot_w,seat,facecolor="#e6f1f7",edgecolor=BLUE))
    ax2.add_patch(Rectangle((fit,seat),width,height,facecolor="#e1e5e8",edgecolor=INK))
    for x in (-post,slot_w):
        ax2.add_patch(Rectangle((x,0),post,seat+height-C["REAR_BATTERY_BRACKET_CLAMP_TRAVEL"],facecolor="#e6f1f7",edgecolor=BLUE))
        ax2.plot([x+post/2,x+post/2],[seat+height+bar_t-C["REAR_BATTERY_BRACKET_SCREW_LENGTH"],seat+height+bar_t+3],color=PURPLE,lw=2)
    ax2.add_patch(Rectangle((-post,seat+height),bar_length,bar_t,facecolor="#ccd3dc",edgecolor=PURPLE))
    dim_v(ax2,seat,seat+height,case_right+10,slot_w,"REAR_BATTERY_THICKNESS")
    ax2.text(slot_w/2,seat+height/2,f"X {width:g} x Z {height:g} mm",ha="center",va="center",fontsize=7,color=INK)
    ax2.text(slot_w/2,C["BASE_HEIGHT"]-9,
             f"Base {C['BASE_HEIGHT']:g} mm / body {C['BODY_HEIGHT']:g} mm",ha="center",fontsize=6,color=GRAY)
    setup(ax2,case_left-8,case_right+22,-10,C["BODY_HEIGHT"]+12)
    note_box(fig,[0.065,0.16,0.42,0.20],"INTERNAL FIT AND RETENTION",[
        f"Flat pack X/Y/Z: {width:g} x {length:g} x {height:g} mm; seat Z={seat:g} mm.",
        f"Pack centered east-west: Y=-{length/2:g} to +{length/2:g} mm; bottom bolt Y=0.",
        f"USB face toward +Y; plug space Y=+{length/2:g} to +{length/2+usb:g} mm.",
        f"Bar across X: {bar_length:g} x {bar_w:g} x {bar_t:g} mm; two M3 x {C['REAR_BATTERY_BRACKET_SCREW_LENGTH']:g} screws.",
        f"Rigid base: two M3 x {C['REAR_BATTERY_BRACKET_INSERT_DEPTH']:g} heat-set inserts; TPU base uses pointed-M3 pilots.",
        f"Both ends: matching {C['REAR_BATTERY_END_STOP_HEIGHT']:g} mm-high stops, {C['REAR_BATTERY_END_STOP_WIDTH']:g} mm across each bottom corner.",
        "Ports must clear those two low corners; remove bar and lift to release pack.",
    ],PURPLE)
    note_box(fig,[0.515,0.16,0.42,0.20],"COOLING AND PRINT ENVELOPE",[
        f"Fan plan overlap <= {max(0.0,C['REAR_BATTERY_FAN_OVERLAP_FRACTION']*C['REAR_BATTERY_WIDTH']-3*fit):g} mm; screw-to-roof gap >= {C['REAR_BATTERY_AIR_GAP']:g} mm.",
        f"Base height {C['BASE_HEIGHT']:g} mm; main body height {C['BODY_HEIGHT']:g} mm. Rear lid screws move aft.",
        f"Each STL / 3MF plate must fit {C['PRINT_BED_WIDTH_MM']:g} x {C['PRINT_BED_DEPTH_MM']:g} mm; logs report the solved footprint.",
        f"A {C['REAR_BATTERY_CABLE_DIAMETER']:g} mm cable exit connects the USB space to the camera chamber.",
        f"Outer envelope mirrors about Y=0; rear corner radius {C['REAR_BATTERY_BAY_CORNER_RADIUS']:g} mm.",
    ],GREEN)
    pdf.savefig(fig)
    plt.close(fig)


def page_optics(pdf):
    fig = new_sheet(3, "CAMERA AXES, EYES & LENS OUTSET",
                    "Camera half-angle is a primary shell-shape input; the nose broadens when tighter overlap requires it")
    ax = panel(fig, [0.065, 0.48, 0.49, 0.39], "CAMERA CENTERLINES", "TOP / PLAN")
    half = float(val("CAMERA_HALF_ANGLE_DEG", 35.0))
    sep = 2 * half
    origin = (74, 0)
    ax.add_patch(Polygon([(-80,-60),(95,-78),(105,78),(-80,60)], closed=True,
                         facecolor="#edf4f7", edgecolor=BLUE, lw=1.3))
    for sign in (-1, 1):
        angle = 180 + sign * half
        rad = math.radians(angle)
        cx, cy = 25, sign * 25
        ax.add_patch(Polygon(rotated_rect(cx, cy, 44, 32, angle), closed=True,
                             facecolor="#d7dde2", edgecolor=INK, lw=1.0))
        ax.plot([cx, cx + 105*math.cos(rad)], [cy, cy + 105*math.sin(rad)],
                color=ORANGE, lw=1.3)
        ax.add_patch(Circle((cx + 20*math.cos(rad), cy + 20*math.sin(rad)), 6,
                            facecolor=ORANGE, edgecolor=INK, lw=0.6))
    ax.add_patch(Arc(origin, 68, 68, theta1=180-half, theta2=180+half,
                     edgecolor=ORANGE, lw=1.2))
    ax.text(44, 0, "2 x CAMERA_HALF_ANGLE_DEG\n(full camera-axis separation)", ha="center", va="center",
            fontsize=8, color=ORANGE, bbox=dict(fc=WHITE, ec=ORANGE, lw=0.6))
    leader(ax, (-55, 0), (-5, 62), "axes centered on eye openings", ORANGE)
    centerline(ax, (-95, 0), (112, 0))
    setup(ax, -100, 115, -92, 92)

    ax2 = panel(
        fig,
        [0.58, 0.48, 0.355, 0.39],
        "DIRECT OPEN EYE MOUTH",
        "NORMAL TO EYE",
    )
    mw = float(val("EYE_MOUTH_WIDTH", 64.0)); mh = float(val("EYE_MOUTH_HEIGHT", 52.0))
    ax2.add_patch(FancyBboxPatch((-mw/2,-mh/2), mw,mh,
                                 boxstyle=f"round,pad=0,rounding_size={val('EYE_MOUTH_CORNER_RADIUS',14.5)}",
                                 facecolor=WHITE, edgecolor=BLUE, lw=1.6))
    slot = float(val("EYE_TOP_LOADING_SLOT_WIDTH",44.0))
    ax2.add_patch(Rectangle((-slot/2,0),slot,mh/2+10,facecolor="#fff5ea",edgecolor=ORANGE,lw=0.8,ls="--"))
    dim_h(ax2,-mw/2,mw/2,mh/2+7,mh/2,"EYE_MOUTH_WIDTH")
    dim_v(ax2,-mh/2,mh/2,-mw/2-14,-mw/2,"EYE_MOUTH_HEIGHT")
    dim_h(ax2,-slot/2,slot/2,8,0,"EYE_TOP_LOADING_SLOT_WIDTH",ORANGE)
    leader(ax2,(mw/2-6,mh/2-5),(50,28),"EYE_MOUTH_CORNER_RADIUS",PURPLE,"right")
    setup(ax2,-55,58,-43,47)

    ax3 = panel(
        fig,
        [0.065, 0.195, 0.49, 0.225],
        "NO ANNULAR RING / DIRECT SHELL MOUTH",
        "LOWER-EYE SECTION",
    )
    recess = float(val("EYE_MOUTH_MAX_RECESS_DEPTH", 18.0))
    relief = float(val("EYE_ADJUSTABLE_BODY_RELIEF_DEPTH", 3.0))
    datum_depth = float(val("EYE_FRONT_DATUM_DEPTH", 2.0))
    eye_advance = float(val("ADJUSTABLE_EYE_FORWARD_CLEARANCE_OFFSET", 1.75))
    ax3.add_patch(FancyBboxPatch((-50, 6), 31, 26, boxstyle="round,pad=0,rounding_size=3",
                                 facecolor="#d7dde2", edgecolor=INK, lw=1.0))
    ax3.add_patch(Rectangle((-19, 12), 46, 14, facecolor="#f3c7aa", edgecolor=ORANGE, lw=0.9))
    ax3.plot([19, 19], [-16, 36], color=BLUE, lw=0.8, ls="--")
    ax3.add_patch(Rectangle((19, -15), 8, 10, facecolor="#cce0ec", edgecolor=BLUE, lw=1.2))
    ax3.plot([19, 19], [-5, 5], color=WHITE, lw=4.0)
    leader(ax3, (19, 0), (-49, -10), "mouth cutter passes directly\nthrough the enclosure shell", BLUE)
    leader(ax3, (27, 19), (43, 30), "lens face projects into\nunobstructed eye mouth", ORANGE)
    leader(ax3, (-5, 8), (-50, 1), "camera location retained by\nindependent shell-rooted datums", GREEN)
    setup(ax3, -58, 68, -31, 41)

    note_box(fig,[0.58,0.195,0.355,0.225],"PLACEMENT RULES",
             ["CAMERA_FORWARD_PLACEMENT_MODE",
              "CAMERA_FIXED_INDEPENDENT_FORWARD_ADVANCE_ENABLED",
              "ADJUSTABLE_EYE_FORWARD_CLEARANCE_OFFSET",
              "EYE_ADJUSTABLE_BODY_RELIEF_DEPTH / EYE_FRONT_DATUM_DEPTH",
              "EYE_MOUTH_MAX_RECESS_DEPTH",
              "minimum yaw-sweep protrusion: CAMERA_LENS_MIN_SWEEP_EYE_FACE_PROTRUSION",
              "Lid eye filler faces follow the actual outer shell contour.",
              "EYE_TOP_LOADING_CHEEK_CHAMFER_DEPTH: internal 45-degree lead-in.",
              "EYE_TOP_LOADING_CHEEK_FRONT_LAND: retains the outside slot edge."],ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_vertical(pdf):
    fig = new_sheet(4,"VERTICAL CAMERA PACKAGING & FLOOR AIRFLOW",
                    "The MISSION 1 body is supported above the floor; the full reference envelope includes buttons and lens")
    ax = panel(fig,[0.065,0.40,0.53,0.47],"CAMERA + SUPPORT DATUM","SIDE SECTION")
    floor=float(val("BOTTOM_THICKNESS",3.2)); gap=float(val("CAMERA_FLOOR_CLEARANCE",4.5))
    body_h=float(cam("BODY_HEIGHT",51.0)); env_h=float(cam("REFERENCE_ENVELOPE_HEIGHT",54.0))
    body_d=float(cam("BODY_DEPTH",27.8)); env_d=float(cam("REFERENCE_ENVELOPE_DEPTH",44.4))
    lens_proj=env_d-body_d
    ax.add_patch(Rectangle((-52,0),104,floor,facecolor="#b9d4e4",edgecolor=BLUE,lw=1.2))
    ax.add_patch(Rectangle((-30,floor),12,gap,facecolor="#dcebdd",edgecolor=GREEN,lw=0.8))
    ax.add_patch(Rectangle((18,floor),12,gap,facecolor="#dcebdd",edgecolor=GREEN,lw=0.8))
    ax.add_patch(FancyBboxPatch((-39,floor+gap),78,body_h,boxstyle="round,pad=0,rounding_size=4",
                                facecolor="#d7dde2",edgecolor=INK,lw=1.2))
    ax.add_patch(FancyBboxPatch((-26,floor+gap+body_h-5),17,3,boxstyle="round,pad=0,rounding_size=1",
                                facecolor=GRAY,edgecolor=INK,lw=0.7))
    ax.add_patch(Rectangle((-34,floor+gap+12),27,lens_proj,facecolor=ORANGE,edgecolor=INK,lw=0.7))
    for x in (-10,0,10):
        ax.add_patch(FancyArrowPatch((x,floor+1),(x,floor+gap+22),arrowstyle="-|>",
                                     mutation_scale=8,color=GREEN,lw=1.1))
    dim_v(ax,floor,floor+gap,-48,-39,"CAMERA_FLOOR_CLEARANCE",GREEN)
    dim_v(ax,floor+gap,floor+gap+body_h,47,39,camera_var("BODY_HEIGHT"))
    dim_v(ax,floor+gap,floor+gap+env_h,58,39,camera_var("REFERENCE_ENVELOPE_HEIGHT"),PURPLE)
    dim_h(ax,-39,39,floor+gap+body_h+12,floor+gap+body_h,camera_var("BODY_WIDTH"))
    leader(ax,(-20,floor+gap+12),(-48,40),
           "REFERENCE_ENVELOPE_DEPTH\n- BODY_DEPTH",ORANGE)
    setup(ax,-64,70,-4,80)

    ax2=panel(fig,[0.62,0.48,0.315,0.39],"VENTED SUPPORT PADS","BOTTOM / PLAN")
    pad_l=float(val("CAMERA_SUPPORT_PAD_RADIAL_LENGTH",19)); pad_w=float(val("CAMERA_SUPPORT_PAD_TANGENTIAL_WIDTH",12)); spacing=float(val("CAMERA_SUPPORT_PAD_TANGENTIAL_SPACING",36))
    ax2.add_patch(FancyBboxPatch((-39,-14),78,28,boxstyle="round,pad=0,rounding_size=4",
                                 facecolor="none",edgecolor=INK,lw=1.0))
    for y in (-spacing/2,spacing/2):
        ax2.add_patch(Rectangle((-pad_l/2,y-pad_w/2),pad_l,pad_w,facecolor="#dcebdd",edgecolor=GREEN,lw=1.1))
    dim_v(ax2,-spacing/2,spacing/2,44,39,"CAMERA_SUPPORT_PAD_TANGENTIAL_SPACING")
    dim_h(ax2,-pad_l/2,pad_l/2,-29,-14,"CAMERA_SUPPORT_PAD_RADIAL_LENGTH")
    dim_v(ax2,-pad_w/2,pad_w/2,-44,-39,"CAMERA_SUPPORT_PAD_TANGENTIAL_WIDTH")
    ax2.add_patch(FancyArrowPatch((-31,0),(31,0),arrowstyle="-|>",mutation_scale=10,color=GREEN,lw=1.3))
    ax2.text(0,3,"open cooling path",ha="center",color=GREEN,fontsize=7.5)
    setup(ax2,-58,62,-40,40)

    note_box(fig,[0.065,0.18,0.255,0.15],"VERTICAL DEFAULTS",
             [f"minimum accepted floor gap: {mm('CAMERA_MIN_FLOOR_AIR_GAP',3)}",
              "EYE_CENTER_Z = None (derived from camera)",
              "BODY_HEIGHT / REFERENCE_ENVELOPE_HEIGHT",
              "BASE_HEIGHT"],BLUE)
    note_box(fig,[0.34,0.18,0.255,0.15],"AIRFLOW INTENT",
             ["Rear fans wash the camera back and sides.",
              "Split rear guides and vented tray preserve flow.",
              "Raised support pads maintain under-body passage.",
              "Lens-to-mouth gaps act as forward exhausts."],GREEN)
    note_box(fig,[0.62,0.18,0.315,0.23],"MISSION 1 REFERENCE ENVELOPE",
             ["BODY_WIDTH / BODY_DEPTH / BODY_HEIGHT",
              "REFERENCE_ENVELOPE_WIDTH / REFERENCE_ENVELOPE_DEPTH / REFERENCE_ENVELOPE_HEIGHT",
              "LENS_FACE_WIDTH / LENS_FACE_HEIGHT",
              "LENS_FACE_Y",
              "Full envelope includes lens projection and controls.",
              "Dummy is upright unless CAMERA_UPSIDE_DOWN=True."],PURPLE)
    pdf.savefig(fig); plt.close(fig)


def page_lid(pdf):
    case_mode=str(val("CASE_BODY_MATERIAL_MODE","TPU"))
    lid_mode=str(val("LID_MATERIAL_MODE","TPU"))
    fig=new_sheet(5,"LID, HIDDEN FRONT ANCHOR & M3 HARDWARE",
                  f"base={case_mode}, lid={lid_mode}: TPU lid is the normal fan-damping configuration")
    ax=panel(fig,[0.065,0.43,0.46,0.44],"SCREWS + HIDDEN FRONT ANCHOR","SCHEMATIC / TARGETS")
    body_depth=float(val("BODY_WIDTH",160.0)); body_width=float(val("BODY_DEPTH",233.661))
    rear_scale=float(val("REAR_WIDTH_TAPER_SCALE",0.75)); taper_start=float(val("REAR_WIDTH_TAPER_START_FRACTION",0.55))
    outline=soft_triangle(body_depth,body_width,rear_scale,taper_start)
    compact=str(val("FAN_MOUNT_MODE","")) == "rear_wall_pair" and bool(val("REAR_CABLE_ENTRIES_ENABLED",False))
    shift=float(val("COMPACT_REAR_WALL_X",40.0))-body_depth/2 if compact else 0.0
    outline=[(x+shift,y) for x,y in outline]
    ax.add_patch(Polygon(outline,closed=True,facecolor="#edf4f7",edgecolor=BLUE,lw=1.3))
    post_d=float(val("FASTENER_POST_DIAMETER",10.5))
    placement=str(val("FASTENER_POST_PLACEMENT","auto"))
    position_variable=(
        "MANUAL_FASTENER_POST_POSITIONS_XY"
        if placement == "manual"
        else "FASTENER_POST_TARGETS_XY"
    )
    fallback_points=((-5.0,-95.0),(-5.0,95.0))
    points=tuple(tuple(point) for point in val(position_variable,fallback_points))
    if compact:
        rear=float(val("COMPACT_REAR_WALL_X",40.0))-float(val("BODY_WALL_THICKNESS",3.2))
        clearance=float(val("REAR_FAN_LID_POST_CLEARANCE_DEPTH",50.0))
        half=max(float(val("REAR_FAN_FRAME_SIZE",40.0)),float(val("FAN_GASKET_OUTER_SIZE",42.0)))/2+float(val("REAR_FAN_BODY_CLEARANCE",1.0))
        for y in configured_rear_fan_centers():
            ax.add_patch(Rectangle((rear-clearance,y-half),clearance,2*half,
                                  facecolor="#dcebdd",edgecolor=GREEN,lw=0.8,ls="--",alpha=0.7))
        dim_h(ax,rear-clearance,rear,0,28,"REAR_FAN_LID_POST_CLEARANCE_DEPTH",GREEN)
    for index,(x,y) in enumerate(points,1):
        ax.add_patch(Circle((x,y),post_d/2,facecolor=WHITE,edgecolor=PURPLE,lw=1.3,
                            ls="--" if placement == "auto" else "-"))
        ax.add_patch(Circle((x,y),1.7,facecolor=PURPLE,edgecolor="none"))
        ax.text(x+5,y+5,str(index),color=PURPLE,fontsize=7,weight="bold")
    centerline(ax,(-body_depth/2+shift-10,0),(body_depth/2+shift+10,0))
    leader(ax,points[0],(shift-body_depth*0.46,-body_width*0.43),
           f"{position_variable}\n{'auto-solver starting targets' if placement == 'auto' else 'manual post centers'}",PURPLE)
    leader(ax,points[1],(shift+body_depth*0.46,body_width*0.43),
           "FASTENER_POST_DIAMETER",PURPLE,"right")
    leader(ax,(shift,0),(shift-body_depth*0.46,-body_width*0.10),
           "FASTENER_POST_PLACEMENT",BLUE,"right")
    setup(ax,shift-body_depth/2-20,shift+body_depth/2+20,-body_width/2-20,body_width/2+20)

    receiver_title=(
        "RIGID: SOCKET-HEAD + HEAT INSERT"
        if case_mode == "RIGID"
        else "TPU: POINTED M3 + BLIND PILOT"
    )
    ax2=panel(fig,[0.55,0.43,0.385,0.44],receiver_title,"SECTION")
    lid_t=float(val("LID_THICKNESS",4.653)); post_h=34
    ax2.add_patch(Rectangle((-46,post_h),92,lid_t,facecolor="#ccebd7",edgecolor=GREEN,lw=1.2))
    ax2.add_patch(Rectangle((-post_d/2,0),post_d,post_h,facecolor="#cce0ec",edgecolor=BLUE,lw=1.2))
    hole_name=("HEAT_INSERT_HOLE_DIAMETER" if case_mode == "RIGID" else "CASE_BODY_TPU_M3_PILOT_DIAMETER")
    depth_name=("HEAT_INSERT_HOLE_DEPTH" if case_mode == "RIGID" else "CASE_BODY_TPU_M3_PILOT_MAX_DEPTH")
    hole=float(val(hole_name,4 if case_mode == "RIGID" else 1.8)); depth=float(val(depth_name,15.5 if case_mode == "RIGID" else 12))
    ax2.add_patch(Rectangle((-hole/2,post_h-depth),hole,depth+lid_t,facecolor=WHITE,edgecolor=INK,lw=0.7))
    cb=float(val("LID_SCREW_HEAD_COUNTERBORE_DIAMETER",6.2)); cbd=float(val("LID_SCREW_HEAD_COUNTERBORE_DEPTH",3.3))
    ax2.add_patch(Rectangle((-cb/2,post_h+lid_t-cbd),cb,cbd,facecolor="#fff5ea",edgecolor=ORANGE,lw=0.9))
    if case_mode == "RIGID":
        lead=float(val("HEAT_INSERT_LEADIN_DIAMETER",4.8)); leadd=float(val("HEAT_INSERT_LEADIN_DEPTH",1))
        ax2.add_patch(Polygon([(-lead/2,post_h),(-hole/2,post_h-leadd),(hole/2,post_h-leadd),(lead/2,post_h)],
                              closed=True,facecolor="#f7d9c5",edgecolor=ORANGE,lw=0.7))
        ax2.add_patch(Rectangle((-2.3,post_h-depth+1),4.6,depth-3,facecolor="#d8b66a",edgecolor=INK,lw=0.8,hatch="///"))
    else:
        ax2.add_patch(Rectangle((-1.5,post_h-depth+2.5),3.0,depth-2.5,facecolor="#b9c0c5",edgecolor=INK,lw=0.8))
        ax2.add_patch(Polygon([(-1.5,post_h-depth+2.5),(1.5,post_h-depth+2.5),(0,post_h-depth-1.5)],
                              closed=True,facecolor="#b9c0c5",edgecolor=INK,lw=0.8))
    dim_h(ax2,-post_d/2,post_d/2,-6,0,"FASTENER_POST_DIAMETER")
    dim_h(ax2,-hole/2,hole/2,14,20,hole_name,ORANGE)
    dim_v(ax2,post_h-depth,post_h,-42,-post_d/2,depth_name,ORANGE)
    dim_v(ax2,post_h,post_h+lid_t,37,46,"LID_THICKNESS",GREEN)
    leader(ax2,(cb/2,post_h+lid_t-cbd/2),(25,48),
           "LID_SCREW_HEAD_COUNTERBORE_DIAMETER\nLID_SCREW_HEAD_COUNTERBORE_DEPTH",ORANGE,"right")
    leader(ax2,(0,post_h+lid_t),(49,52),f"shank clearance dia {mm('LID_SCREW_CLEARANCE_DIAMETER',3.4)}",BLUE,"right")
    setup(ax2,-53,57,-12,58)

    ax3=panel(fig,[0.065,0.135,0.50,0.235],"HIDDEN NOSE-FIRST FRONT ANCHOR","RADIAL SECTION")
    slot_depth_name=("LID_FRONT_ANCHOR_RIGID_SLOT_DEPTH" if case_mode == "RIGID" else "LID_FRONT_ANCHOR_TPU_SLOT_DEPTH")
    tab_thickness_name=("LID_FRONT_ANCHOR_RIGID_TAB_THICKNESS" if lid_mode == "RIGID" else "LID_FRONT_ANCHOR_TPU_TAB_THICKNESS")
    tab_width_name=("LID_FRONT_ANCHOR_RIGID_TAB_WIDTH" if lid_mode == "RIGID" else "LID_FRONT_ANCHOR_TPU_TAB_WIDTH")
    root_name=("LID_FRONT_ANCHOR_RIGID_ROOT_LENGTH" if lid_mode == "RIGID" else "LID_FRONT_ANCHOR_TPU_ROOT_LENGTH")
    # Base receiver surrounds a blind pocket; the green lid tongue enters from the inside.
    ax3.add_patch(Rectangle((4,0),42,5,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax3.add_patch(Rectangle((4,16),42,6,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax3.add_patch(Rectangle((42,5),4,11,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax3.add_patch(Rectangle((-18,22),64,5,facecolor="#ccebd7",edgecolor=GREEN,lw=1.1))
    ax3.add_patch(Rectangle((-12,8),51,6,facecolor="#ccebd7",edgecolor=GREEN,lw=1.1))
    ax3.add_patch(Rectangle((-12,8),16,16,facecolor="#ccebd7",edgecolor=GREEN,lw=1.1))
    ax3.add_patch(FancyArrowPatch((-35,11),(-15,11),arrowstyle="-|>",mutation_scale=10,color=ORANGE,lw=1.4))
    ax3.text(-36,15,"INSERT FRONT FIRST",fontsize=7,color=ORANGE,weight="bold")
    dim_h(ax3,4,42,-7,0,slot_depth_name,ORANGE)
    dim_v(ax3,8,14,52,46,tab_thickness_name,GREEN)
    leader(ax3,(21,11),(55,24),tab_width_name,GREEN,"right")
    leader(ax3,(-4,18),(-39,24),root_name,GREEN)
    leader(ax3,(44,10),(60,3),"LID_FRONT_ANCHOR_EXTERIOR_SKIN",BLUE,"right")
    setup(ax3,-45,68,-10,34)

    note_box(fig,[0.585,0.135,0.35,0.235],"ASSEMBLY / STRENGTH",
             ["1. Hold the lid rear edge raised.",
              "2. Slide the broad front tongue into the hidden receiver.",
              f"3. Lower the rear onto the {len(points)} screw posts.",
              f"Base receiver: CASE_BODY_MATERIAL_MODE = {case_mode}",
              f"Lid / tongue: LID_MATERIAL_MODE = {lid_mode}",
              f"Active root: {root_name}",
              "TPU lid uses the wider, thicker, deeply rooted tongue.",
              "TPU lid damps fan vibration across the broad roof.",
              "Locating lip: LID_LIP_DEPTH / LID_LIP_THICKNESS / LID_LIP_CLEARANCE"],PURPLE)
    pdf.savefig(fig); plt.close(fig)


def page_retention(pdf):
    fig=new_sheet(6,"CAMERA CRADLE & REMOVABLE BRACKETS",
                  "Snug fixed guides, monolithic L-corner upper locators and split rear stops retain the camera while preserving airflow")
    ax=panel(fig,[0.065,0.43,0.48,0.44],"FIXED CRADLE","TOP")
    bw=float(cam("BODY_WIDTH",78)); bd=float(cam("BODY_DEPTH",27.8))
    ax.add_patch(FancyBboxPatch((-bw/2,-bd/2),bw,bd,boxstyle="round,pad=0,rounding_size=4",
                                facecolor="#e1e5e8",edgecolor=INK,lw=1.1))
    guide_t=float(val("CAMERA_CRADLE_SIDE_GUIDE_THICKNESS",7)); guide_l=float(val("CAMERA_CRADLE_SIDE_GUIDE_RADIAL_LENGTH",8))
    ax.add_patch(Rectangle((-bw/2-guide_t,-bd/2),guide_t,guide_l,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    datum_w=float(val("CAMERA_FRONT_STOP_FLOOR_DATUM_WIDTH",8)); datum_plot_depth=12.0
    ax.add_patch(Rectangle((-bw/2+9,-bd/2-datum_plot_depth),datum_w,datum_plot_depth,
                           facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    rear_t=float(val("CAMERA_CRADLE_REAR_GUIDE_THICKNESS",7)); rear_w=float(val("CAMERA_CRADLE_REAR_GUIDE_TANGENTIAL_WIDTH",50)); air=float(val("CAMERA_CRADLE_REAR_GUIDE_CENTER_AIR_GAP",18))
    seg=(rear_w-air)/2
    for sign in (-1,1):
        x0=sign*air/2 + (0 if sign>0 else -seg)
        ax.add_patch(Rectangle((x0,bd/2),seg,rear_t,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax.add_patch(FancyArrowPatch((0,bd/2+rear_t+13),(0,bd/2-9),arrowstyle="-|>",mutation_scale=10,color=GREEN,lw=1.2))
    dim_h(ax,-air/2,air/2,bd/2+rear_t+8,bd/2+rear_t,"CAMERA_CRADLE_REAR_GUIDE_CENTER_AIR_GAP",GREEN)
    dim_h(ax,-rear_w/2,rear_w/2,-bd/2-14,-bd/2,"CAMERA_CRADLE_REAR_GUIDE_TANGENTIAL_WIDTH")
    dim_v(ax,-bd/2,-bd/2+guide_l,-bw/2-guide_t-8,-bw/2-guide_t,"CAMERA_CRADLE_SIDE_GUIDE_RADIAL_LENGTH")
    leader(ax,(-bw/2-guide_t/2,-bd/2+4),(-63,20),
           "CAMERA_CRADLE_SIDE_GUIDE_THICKNESS\nCAMERA_CRADLE_SIDE_GUIDE_HEIGHT",BLUE)
    leader(ax,(-bw/2+9+datum_w/2,-bd/2-datum_plot_depth/2),(-56,-31),
           "lower datum runs into solid shell\n(not a projection-thick tab)",ORANGE)
    setup(ax,-72,72,-40,46)

    ax2=panel(fig,[0.57,0.43,0.365,0.44],"UPPER CLAMP + L LOCATORS","EXPLODED")
    thick=float(val("CAMERA_BRACKET_THICKNESS",4.8)); locator_t=float(val("CAMERA_BRACKET_USB_SIDE_LOCATOR_THICKNESS",5)); locator_h=float(val("CAMERA_BRACKET_USB_SIDE_LOCATOR_HEIGHT",6)); locator_l=float(val("CAMERA_BRACKET_USB_SIDE_LOCATOR_RADIAL_LENGTH",10))
    ax2.add_patch(FancyBboxPatch((-39,0),78,51,boxstyle="round,pad=0,rounding_size=4",
                                 facecolor="#e1e5e8",edgecolor=INK,lw=1.0))
    ax2.add_patch(Rectangle((-43,61),86,thick,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2))
    # continuous L cheeks + roof overlap
    for sign in (-1,1):
        x=sign*(39+locator_t/2)
        ax2.add_patch(Rectangle((x-locator_t/2,51-locator_h),locator_t,10+locator_h,
                                facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
        ax2.add_patch(Polygon([(x-locator_t/2,61),(x+locator_t/2,61),(sign*31,51),(sign*36,51)],
                              closed=True,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    ax2.add_patch(Rectangle((-39,48),16,3,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    ax2.add_patch(Rectangle((23,48),16,3,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    dim_v(ax2,61,61+thick,-52,-43,"CAMERA_BRACKET_THICKNESS",ORANGE)
    dim_v(ax2,51-locator_h,51,58,43,"CAMERA_BRACKET_USB_SIDE_LOCATOR_HEIGHT",ORANGE)
    ax2.text(0,74,"monolithic roof spans both side guides",ha="center",va="center",
             fontsize=7.2,color=ORANGE,weight="bold")
    leader(ax2,(-42,55),(-65,33),
           "CAMERA_BRACKET_USB_SIDE_LOCATOR_THICKNESS\nCAMERA_BRACKET_USB_SIDE_LOCATOR_RADIAL_LENGTH",ORANGE)
    ax2.text(0,20,"continuous L-return\n(no butt-jointed tab)",ha="center",va="center",
             fontsize=7.2,color=PURPLE,
             bbox=dict(boxstyle="round,pad=0.18",fc=WHITE,ec=PURPLE,lw=0.55),zorder=30)
    setup(ax2,-70,75,-8,82)

    ax3=panel(fig,[0.065,0.18,0.48,0.18],"UPPER ANTI-TILT FRONT STOP","SIDE SECTION")
    contact_h=float(val("CAMERA_FRONT_STOP_UPPER_CONTACT_HEIGHT",3.5))
    contact_w=float(val("CAMERA_FRONT_STOP_UPPER_CONTACT_WIDTH",3.5))
    gusset_angle=float(val("CAMERA_FRONT_STOP_UPPER_GUSSET_PRINT_ANGLE_DEG",45))
    z0=25; z1=z0+contact_h; root_x=16
    root_z=z0-root_x*math.tan(math.radians(gusset_angle))
    ax3.add_patch(Rectangle((-22,12),22,32,facecolor="#e1e5e8",edgecolor=INK,lw=1.0))
    ax3.add_patch(Rectangle((root_x,root_z-3),4,46-root_z,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax3.add_patch(Polygon([(0,z0),(0,z1),(root_x,z1),(root_x,root_z)],closed=True,
                          facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2))
    leader(ax3,(-1,(z0+z1)/2),(-43,20),"CAMERA_FRONT_STOP_UPPER_CONTACT_HEIGHT",ORANGE)
    leader(ax3,(0,(z0+z1)/2),(-43,35),"CAMERA_FRONT_STOP_UPPER_CONTACT_WIDTH",ORANGE)
    leader(ax3,(8,(z0+root_z)/2),(42,10),"CAMERA_FRONT_STOP_UPPER_GUSSET_PRINT_ANGLE_DEG",GREEN,"right")
    leader(ax3,(root_x,20),(40,46),"monolithic root into\nsolid front shell",BLUE,"right")
    setup(ax3,-48,48,-2,50)

    note_box(fig,[0.57,0.18,0.365,0.22],"PRINTED CLAMPS AND FIXED USB TEE",
             [f"Fixed rail travel {C['CAMERA_BRACKET_CLAMP_PRELOAD_Z']:g} mm near the posts and "
              f"{C['CAMERA_BRACKET_CLAMP_PRELOAD_Z'] + C['CAMERA_BRACKET_FIXED_EXTRA_POST_LOWERING_Z']:g} mm at the far end.",
              f"Rotating bridge travel {C['CAMERA_HOLD_DOWN_DEFLECTION']:g} mm after seating the tray.",
              "Omit foam. Check all three contacts, button access and free yaw.",
              f"Fixed tee envelope {C['CAMERA_USB_TEE_WIDTH']:g} mm wide, {C['CAMERA_USB_TEE_DEPTH']:g} mm out.",
              f"Vertical passage diameter {C['CAMERA_USB_RISER_DIAMETER']:g} mm at {C['CAMERA_USB_RISER_OFFSET']:g} mm from the side.",
              "Lead turns outboard and back below the lid to the rear slots."], ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_worm(pdf):
    fig=new_sheet(7,"PURCHASED WORM & HORIZONTAL PRINTED JOURNALS",
                  "CAMERA_WORM_SHAFT_DIAMETER runs in CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER printed journals at both split saddles and the wall passage")
    shaft=float(val("CAMERA_WORM_SHAFT_DIAMETER",4.0))
    module=float(val("CAMERA_GEAR_MODULE",0.5))
    diameter_quotient=float(val("CAMERA_WORM_DIAMETER_QUOTIENT",18.0))
    worm_od=(diameter_quotient+2.0)*module
    hub_od=float(val("CAMERA_WORM_PLAIN_HUB_DIAMETER",10.0))
    total=float(val("CAMERA_WORM_LENGTH",20.0))
    threaded=float(val("CAMERA_WORM_THREADED_LENGTH",15.0))
    hub=float(val("CAMERA_WORM_PLAIN_HUB_LENGTH",5.0))
    bore=float(val("CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER",4.24))
    max_clear=float(val("CAMERA_WORM_PLAIN_BUSHING_MAX_DIAMETRAL_CLEARANCE",0.40))

    ax=panel(fig,[0.065,0.48,0.55,0.39],"PURCHASED 1-START WORM ON STAINLESS SHAFT","SIDE")
    ax.add_patch(Rectangle((-24,-shaft/2),72,shaft,facecolor="#9ba6ae",edgecolor=INK,lw=0.8))
    ax.add_patch(Rectangle((0,-worm_od/2),threaded,worm_od,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2))
    ax.add_patch(Rectangle((threaded,-hub_od/2),hub,hub_od,facecolor="#d8b66a",edgecolor=ORANGE,lw=1.2))
    for x in [i*1.5 for i in range(11)]:
        ax.plot([x-1.2,x+1.2],[-worm_od/2,worm_od/2],color=ORANGE,lw=0.65)
    centerline(ax,(-30,0),(53,0))
    dim_h(ax,0,total,14,worm_od/2,"CAMERA_WORM_LENGTH")
    dim_h(ax,0,threaded,10,worm_od/2,"CAMERA_WORM_THREADED_LENGTH",ORANGE)
    dim_h(ax,threaded,total,-11,-worm_od/2,"CAMERA_WORM_PLAIN_HUB_LENGTH",PURPLE)
    dim_v(ax,-worm_od/2,worm_od/2,-18,0,
          "DERIVED OD:\n(CAMERA_WORM_DIAMETER_QUOTIENT + 2)\n* CAMERA_GEAR_MODULE",ORANGE)
    dim_v(ax,-shaft/2,shaft/2,53,48,"CAMERA_WORM_SHAFT_DIAMETER",BLUE)
    leader(ax,(17.5,0),(31,18),"CAMERA_WORM_PLAIN_HUB_DIAMETER\n(toward enclosure wall)",PURPLE,"right")
    setup(ax,-40,58,-max(17,hub_od/2+8),max(22,hub_od/2+12))

    ax2=panel(fig,[0.64,0.48,0.295,0.39],"SPLIT PRINTED JOURNAL","END SECTION")
    capw=float(val("CAMERA_WORM_CAP_TOTAL_WIDTH",26)); screwsp=float(val("CAMERA_WORM_CAP_SCREW_SPACING",16))
    ax2.add_patch(FancyBboxPatch((-capw/2,0),capw,10,boxstyle="round,pad=0,rounding_size=1.2",
                                 facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.1))
    ax2.add_patch(FancyBboxPatch((-capw/2,-10),capw,10,boxstyle="round,pad=0,rounding_size=1.2",
                                 facecolor="#cce0ec",edgecolor=BLUE,lw=1.1))
    ax2.add_patch(Circle((0,0),bore/2,facecolor=WHITE,edgecolor=RED,lw=1.1))
    ax2.add_patch(Circle((0,0),shaft/2,facecolor="#9ba6ae",edgecolor=INK,lw=0.7))
    for x in (-screwsp/2,screwsp/2):
        ax2.add_patch(Circle((x,5.2),1.7,facecolor=WHITE,edgecolor=PURPLE,lw=0.9))
    dim_h(ax2,-capw/2,capw/2,-16,-10,"CAMERA_WORM_CAP_TOTAL_WIDTH")
    dim_h(ax2,-screwsp/2,screwsp/2,15,10,"CAMERA_WORM_CAP_SCREW_SPACING",PURPLE)
    leader(ax2,(bore/2,0),(25,-4),"CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER",RED,"right")
    leader(ax2,(shaft/2,0),(25,5),
           "derived diametral clearance",BLUE,"right")
    setup(ax2,-22,30,-22,22)

    ax3=panel(fig,[0.065,0.18,0.50,0.22],"THREE HORIZONTAL SUPPORT STATIONS","SCHEMATIC PLAN")
    ax3.plot([-70,72],[0,0],color=GRAY,lw=4.0,solid_capstyle="round")
    for x,label in ((-42,"INNER SPLIT SUPPORT"),(8,"OUTER SPLIT SUPPORT"),(58,"WALL PASSAGE")):
        ax3.add_patch(Rectangle((x-5,-10),10,20,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
        ax3.add_patch(Circle((x,0),3.0,facecolor=WHITE,edgecolor=RED,lw=1.0))
        ax3.text(x,-17,label,ha="center",va="top",fontsize=6.7,color=INK,weight="bold")
    ax3.add_patch(Rectangle((-17,-7),20,14,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    dim_h(ax3,-17,3,13,7,"CAMERA_WORM_LENGTH",ORANGE)
    leader(ax3,(58,3),(73,13),"CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER",RED,"right")
    setup(ax3,-78,78,-27,27)

    note_box(fig,[0.59,0.18,0.345,0.22],"FIT TUNING",
             ["Mode: CAMERA_WORM_BEARINGS_ENABLED",
              "Journal fit: CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER / CAMERA_WORM_PLAIN_BUSHING_MAX_DIAMETRAL_CLEARANCE",
              "Target perceptible drag; test a coupon and hand-ream seated caps only if needed.",
              "Roof: CAMERA_WORM_CAP_MIN_BEARING_ROOF / CAMERA_WORM_CAP_MIN_KEY_ROOF",
              "Insert: CAMERA_WORM_CAP_INSERT_HOLE_DIAMETER / CAMERA_WORM_CAP_INSERT_DEPTH",
              "Deburr the purchased worm bore; set endplay with shims."],PURPLE)
    pdf.savefig(fig); plt.close(fig)


def page_idler_gears(pdf):
    direct=direct_purchased_wheel_drive()
    drive_name=("DIRECT PURCHASED-WHEEL" if direct else "LEGACY COAXIAL-PINION")
    subtitle=(
        "The lowered purchased CAMERA_IDLER_TEETH wheel meshes directly with the worm and the CAMERA_GEAR_EQUIVALENT_TEETH sector"
        if direct else
        "The worm drives CAMERA_IDLER_TEETH; CAMERA_IDLER_PINION_TEETH then drives the CAMERA_GEAR_EQUIVALENT_TEETH sector"
    )
    fig=new_sheet(8,f"{drive_name} TWO-MESH DRIVETRAIN",subtitle)
    module=float(val("CAMERA_GEAR_MODULE",0.5)); sector_teeth=float(val("CAMERA_GEAR_EQUIVALENT_TEETH",170))
    pinion_teeth=float(val("CAMERA_IDLER_PINION_TEETH",30)); wheel_teeth=float(val("CAMERA_IDLER_TEETH",30))
    sector_r=module*sector_teeth/2; pinion_r=module*pinion_teeth/2
    wheel_r=module*wheel_teeth/2; worm_r=float(val("CAMERA_WORM_DIAMETER_QUOTIENT",18))*module/2
    drive_r=wheel_r if direct else pinion_r
    sector_clearance=idler_sector_mesh_clearance()
    sector_cd=sector_r+drive_r+sector_clearance
    worm_cd=wheel_r+worm_r+float(val("CAMERA_WORM_IDLER_MESH_CENTER_CLEARANCE",0.28))

    ax=panel(fig,[0.065,0.40,0.56,0.47],"PITCH CENTERS & POWER FLOW","TOP / PLAN")
    # Match the model: pivot, vertical wheel, and horizontal-worm pitch center
    # are collinear along gear_direction; the worm shaft runs on the
    # perpendicular tangent through that final center.
    pivot=(-26,-18); idler=(pivot[0]+sector_cd,pivot[1]); worm=(idler[0]+worm_cd,idler[1])
    ax.add_patch(Wedge(pivot,sector_r+1,105,255,width=6,facecolor="#cce0ec",edgecolor=BLUE,lw=1.2))
    ax.add_patch(Circle(pivot,2.2,facecolor=WHITE,edgecolor=PURPLE,lw=1.0))
    ax.add_patch(Circle(idler,drive_r,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2))
    if not direct:
        ax.add_patch(Circle(idler,wheel_r-1.2,facecolor="#d8b66a",edgecolor=INK,lw=0.8,ls="--"))
    ax.add_patch(Circle(worm,worm_r,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    ax.plot([worm[0],worm[0]],[worm[1]-30,worm[1]+30],color=GRAY,lw=3.0)
    centerline(ax,(pivot[0],pivot[1]),(idler[0],idler[1]))
    centerline(ax,(idler[0],idler[1]),(worm[0],worm[1]))
    sector_drive_label="WHEEL" if direct else "PINION"
    sector_clearance_name = (
        "CAMERA_IDLER_DIRECT_SECTOR_MESH_CENTER_CLEARANCE"
        if direct else "CAMERA_IDLER_SECTOR_MESH_CENTER_CLEARANCE"
    )
    sector_drive_teeth_name = "CAMERA_IDLER_TEETH" if direct else "CAMERA_IDLER_PINION_TEETH"
    dim_h(ax,pivot[0],idler[0],-47,pivot[1],
          "DERIVED FROM:\nCAMERA_GEAR_MODULE\nCAMERA_GEAR_EQUIVALENT_TEETH\n"
          f"{sector_drive_teeth_name}\n{sector_clearance_name}",BLUE)
    dim_h(ax,idler[0],worm[0],-31,idler[1],
          "DERIVED FROM:\nCAMERA_GEAR_MODULE\nCAMERA_WORM_DIAMETER_QUOTIENT\n"
          "CAMERA_IDLER_TEETH\nCAMERA_WORM_IDLER_MESH_CENTER_CLEARANCE",ORANGE)
    leader(ax,pivot,(-63,28),
           "CAMERA_GEAR_EQUIVALENT_TEETH\nCAMERA_GEAR_MODULE",BLUE)
    idler_note=(
        "LOWERED PURCHASED CAMERA_IDLER_TEETH WHEEL\nDIRECTLY DRIVES SECTOR"
        if direct else
        "PURCHASED WHEEL + PRINTED PINION\nCOAXIAL ON VERTICAL SHAFT"
    )
    leader(ax,idler,(73,-5),idler_note,PURPLE,"right")
    leader(ax,worm,(75,30),"horizontal worm axis\n(plan projection)",ORANGE,"right")
    ax.add_patch(FancyArrowPatch((worm[0]-2,-9),(idler[0]+7,-9),arrowstyle="-|>",mutation_scale=10,color=GREEN,lw=1.2))
    ax.add_patch(FancyArrowPatch((idler[0]-7,-9),(pivot[0]+18,-9),arrowstyle="-|>",mutation_scale=10,color=GREEN,lw=1.2))
    setup(ax,-78,82,-52,48)

    ax2=panel(fig,[0.65,0.52,0.285,0.35],"PURCHASED WORM WHEEL","ELEVATION")
    wheel_od=float(val("CAMERA_IDLER_OUTER_DIAMETER",16)); wheel_h=float(val("CAMERA_IDLER_TOTAL_HEIGHT",12)); tooth_h=float(val("CAMERA_IDLER_TOOTH_FACE_HEIGHT",6)); hub_h=float(val("CAMERA_IDLER_HUB_HEIGHT",6))
    ax2.add_patch(Rectangle((-wheel_od/2,0),wheel_od,tooth_h,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2,hatch="///"))
    ax2.add_patch(Rectangle((-5,tooth_h),10,hub_h,facecolor="#d8b66a",edgecolor=INK,lw=1.0))
    dim_h(ax2,-wheel_od/2,wheel_od/2,-4,0,"CAMERA_IDLER_OUTER_DIAMETER",ORANGE)
    dim_v(ax2,0,wheel_h,12,wheel_od/2,"CAMERA_IDLER_TOTAL_HEIGHT",BLUE)
    dim_v(ax2,0,tooth_h,-12,-wheel_od/2,"CAMERA_IDLER_TOOTH_FACE_HEIGHT",ORANGE)
    ax2.text(8,11.2,"CAMERA_IDLER_TEETH / CAMERA_GEAR_MODULE\nCAMERA_IDLER_BORE_DIAMETER /\nCAMERA_IDLER_HUB_DIAMETER",
             ha="right",va="center",fontsize=5.8,color=PURPLE,
             bbox=dict(boxstyle="round,pad=0.18",fc=WHITE,ec=PURPLE,lw=0.55))
    setup(ax2,-18,25,-7,19)

    if direct:
        ax3=panel(fig,[0.65,0.20,0.285,0.25],"DIRECT FACE ALIGNMENT","SECTION")
        bottom=float(val("BOTTOM_THICKNESS",3.2)); floor_clear=float(val("CAMERA_WORM_FLOOR_CLEARANCE",1.40))
        worm_outer=(float(val("CAMERA_WORM_DIAMETER_QUOTIENT",18))+2.0)*module/2.0
        mesh_z=bottom+floor_clear+worm_outer
        sector_face=float(val("CAMERA_GEAR_FACE_WIDTH",3.6)); tooth_h=float(val("CAMERA_IDLER_TOOTH_FACE_HEIGHT",6.0))
        sector_z0=mesh_z-sector_face/2; tooth_z0=mesh_z-tooth_h/2
        ax3.add_patch(Rectangle((-8,tooth_z0),16,tooth_h,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.1,hatch="///"))
        ax3.add_patch(Rectangle((8.5,sector_z0),8,sector_face,facecolor="#cce0ec",edgecolor=BLUE,lw=1.1))
        centerline(ax3,(-13,mesh_z),(21,mesh_z))
        dim_v(ax3,tooth_z0,tooth_z0+tooth_h,-18,-8,"CAMERA_IDLER_TOOTH_FACE_HEIGHT",ORANGE)
        dim_v(ax3,sector_z0,sector_z0+sector_face,25,16.5,"CAMERA_GEAR_FACE_WIDTH",BLUE)
        leader(ax3,(0,mesh_z),(18,17),
               "DERIVED FROM:\nBOTTOM_THICKNESS\nCAMERA_WORM_FLOOR_CLEARANCE\n"
               "CAMERA_GEAR_MODULE\nCAMERA_WORM_DIAMETER_QUOTIENT",PURPLE,"right")
        setup(ax3,-23,30,3.5,18.5)
    else:
        ax3=panel(fig,[0.65,0.20,0.285,0.25],"PRINTED COAXIAL PINION","TOP")
        pinion_od=module*(pinion_teeth+2); d_bore=float(val("CAMERA_IDLER_PINION_SHAFT_BORE_DIAMETER",4.25)); flat=float(val("CAMERA_IDLER_PINION_SHAFT_FLAT_DEPTH",0.45))
        ax3.add_patch(Circle((0,0),pinion_od/2,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.2))
        ax3.add_patch(Circle((0,0),d_bore/2,facecolor=WHITE,edgecolor=INK,lw=0.8))
        ax3.add_patch(Rectangle((d_bore/2-flat,-d_bore/2),flat,d_bore,facecolor="#f3c7aa",edgecolor=RED,lw=0.8))
        dim_h(ax3,-pinion_od/2,pinion_od/2,-12,-pinion_od/2,
              "CAMERA_GEAR_MODULE * (CAMERA_IDLER_PINION_TEETH + 2)",ORANGE)
        leader(ax3,(d_bore/2-flat/2,0),(14,5),
               "CAMERA_IDLER_PINION_SHAFT_BORE_DIAMETER\nCAMERA_IDLER_PINION_SHAFT_FLAT_DEPTH",RED)
        leader(ax3,(-3,5),(-14,12),
               "CAMERA_IDLER_PINION_TEETH\nCAMERA_GEAR_MODULE",PURPLE)
        setup(ax3,-19,25,-16,17)

    note_box(fig,[0.065,0.18,0.27,0.15],"CENTER-DISTANCE FORMULAS",
             ["Worm-wheel pitch radii derive from CAMERA_GEAR_MODULE,",
              "CAMERA_WORM_DIAMETER_QUOTIENT and CAMERA_IDLER_TEETH.",
              "Add CAMERA_WORM_IDLER_MESH_CENTER_CLEARANCE.",
              f"{sector_drive_label}-sector uses CAMERA_GEAR_EQUIVALENT_TEETH",
              f"and {sector_clearance_name}."],BLUE)
    ratio_lines=(
        ["CAMERA_IDLER_SECTOR_DRIVE_STYLE selects this topology.",
         "CAMERA_WORM_STARTS -> CAMERA_IDLER_TEETH -> CAMERA_GEAR_EQUIVALENT_TEETH",
         "Nominal ratio derives from the three variables above.",
         "Prototype: hand-test the purchased worm-wheel helix against the sector."]
        if direct else
        ["CAMERA_WORM_STARTS -> CAMERA_IDLER_TEETH -> CAMERA_IDLER_PINION_TEETH",
         "then CAMERA_GEAR_EQUIVALENT_TEETH; wheel and pinion are coaxially locked.",
         "Nominal ratio derives from the four variables above.",
         "Use CAMERA_IDLER_PINION_SHAFT_FLAT_DEPTH on CAMERA_IDLER_SHAFT_DIAMETER."]
    )
    note_box(fig,[0.355,0.18,0.27,0.15],"RATIO / PHYSICAL FIT",ratio_lines,ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_idler_assembly(pdf):
    direct=direct_purchased_wheel_drive()
    fig=new_sheet(9,"VERTICAL IDLER JOURNALS & SUPPORT-FREE ASSEMBLY",
                  "The printed post retains the original shaft/collar dimensions; preload the upper cap and wheel before lowering the stack" if direct else
                  "A blind lower printed journal and removable two-arm M3 upper cap support CAMERA_IDLER_SHAFT_DIAMETER; a clamp collar retains it")
    bore=float(val("CAMERA_IDLER_SHAFT_RUNNING_BORE_DIAMETER",4.24)); shaft=float(val("CAMERA_IDLER_SHAFT_DIAMETER",4.0))
    wheel_h=float(val("CAMERA_IDLER_TOTAL_HEIGHT",12)); pinion_h=float(val("CAMERA_IDLER_PINION_FACE_WIDTH",3.6)); cap_t=float(val("CAMERA_IDLER_CAP_THICKNESS",4)); collar_h=float(val("CAMERA_IDLER_SHAFT_TOP_COLLAR_HEIGHT",4))
    lower_gap=float(val("CAMERA_IDLER_LOWER_BUSHING_WHEEL_CLEARANCE",0.15)); wheel_gap=float(val("CAMERA_IDLER_PINION_WHEEL_GAP",0.15)); cap_gap=float(val("CAMERA_IDLER_CAP_WHEEL_CLEARANCE",0.40)); collar_gap=float(val("CAMERA_IDLER_SHAFT_TOP_COLLAR_CLEARANCE",0.15))
    bottom=float(val("BOTTOM_THICKNESS",3.2)); floor_clear=float(val("CAMERA_IDLER_SHAFT_FLOOR_CLEARANCE",0.40))
    module=float(val("CAMERA_GEAR_MODULE",0.5)); worm_floor=float(val("CAMERA_WORM_FLOOR_CLEARANCE",1.40))
    worm_outer=(float(val("CAMERA_WORM_DIAMETER_QUOTIENT",18))+2.0)*module/2.0
    mesh_z=bottom+worm_floor+worm_outer
    tooth_h=float(val("CAMERA_IDLER_TOOTH_FACE_HEIGHT",6.0)); hub_h=float(val("CAMERA_IDLER_HUB_HEIGHT",6.0))
    tooth_at_bottom=val("CAMERA_IDLER_TOOTH_BAND_POSITION","bottom")=="bottom"
    pinion_z0=mesh_z-pinion_h/2.0; pinion_z1=pinion_z0+pinion_h
    if direct:
        tooth_z0=mesh_z-tooth_h/2.0; tooth_z1=tooth_z0+tooth_h
        wheel_z0=tooth_z0 if tooth_at_bottom else tooth_z1-wheel_h
    else:
        wheel_z0=pinion_z1+wheel_gap
        tooth_z0=wheel_z0 if tooth_at_bottom else wheel_z0+wheel_h-tooth_h
        tooth_z1=tooth_z0+tooth_h
    wheel_z1=wheel_z0+wheel_h
    lower_rotating_z=wheel_z0 if direct else pinion_z0-float(val("CAMERA_IDLER_PINION_HUB_EXTENSION",0.5))
    lower_support_top=lower_rotating_z-lower_gap
    cap_z0=wheel_z1+cap_gap; cap_z1=cap_z0+cap_t
    collar_z0=cap_z1+collar_gap; collar_z1=collar_z0+collar_h

    ax=panel(fig,[0.065,0.39,0.45,0.48],"VERTICAL SHAFT STACK","SECTION")
    ax.add_patch(Rectangle((-34,0),68,bottom,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax.add_patch(Rectangle((-5,bottom),10,lower_support_top-bottom,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax.add_patch(Rectangle((-bore/2,floor_clear),bore,max(lower_support_top-floor_clear,0.01),
                           facecolor=WHITE,edgecolor=RED,lw=0.8))
    ax.add_patch(Rectangle((-shaft/2,floor_clear),shaft,collar_z1-floor_clear,facecolor="#9ba6ae",edgecolor=INK,lw=0.7))
    if not direct:
        ax.add_patch(Rectangle((-8,pinion_z0),16,pinion_h,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    # Draw the purchased wheel as a narrow hub plus its wider tooth band so
    # the direct-drive lowering and common sector/worm centerline are visible.
    ax.add_patch(Rectangle((-5,wheel_z0),10,wheel_h,facecolor="#d8b66a",edgecolor=INK,lw=1.0))
    ax.add_patch(Rectangle((-8,tooth_z0),16,tooth_h,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0,hatch="///"))
    ax.add_patch(Rectangle((-17,cap_z0),34,cap_t,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    ax.add_patch(Rectangle((-bore/2,cap_z0),bore,cap_t,facecolor=WHITE,edgecolor=RED,lw=0.8))
    ax.add_patch(Rectangle((-4,collar_z0),8,collar_h,facecolor="#d8b66a",edgecolor=INK,lw=1.0))
    if not direct:
        leader(ax,(-8,(pinion_z0+pinion_z1)/2),(-47,28),"CAMERA_IDLER_PINION_FACE_WIDTH",ORANGE)
    leader(ax,(8,(wheel_z0+wheel_z1)/2),(52,27),"CAMERA_IDLER_TOTAL_HEIGHT",PURPLE,"right")
    leader(ax,(-17,(cap_z0+cap_z1)/2),(-47,24),"CAMERA_IDLER_CAP_THICKNESS",ORANGE)
    leader(ax,(4,(collar_z0+collar_z1)/2),(20,31),"CAMERA_IDLER_SHAFT_TOP_COLLAR_HEIGHT",PURPLE,"right")
    leader(ax,(0,(floor_clear+lower_support_top)/2),(-47,10),
           "CAMERA_IDLER_SHAFT_DIAMETER /\nCAMERA_IDLER_SHAFT_RUNNING_BORE_DIAMETER",RED)
    leader(ax,(8,wheel_z0),(52,6),"CAMERA_IDLER_LOWER_BUSHING_WHEEL_CLEARANCE",GREEN,"right")
    if direct:
        centerline(ax,(-12,mesh_z),(18,mesh_z))
        leader(ax,(8,mesh_z),(52,16),
               "MESH CENTER Z DERIVED FROM:\nBOTTOM_THICKNESS\n"
               "CAMERA_WORM_FLOOR_CLEARANCE\nCAMERA_GEAR_MODULE\n"
               "CAMERA_WORM_DIAMETER_QUOTIENT",GREEN,"right")
    else:
        leader(ax,(8,wheel_z0-0.08),(52,18),"CAMERA_IDLER_PINION_WHEEL_GAP",GREEN,"right")
    setup(ax,-54,58,-1,max(collar_z1+4,33))

    ax2=panel(fig,[0.54,0.48,0.395,0.39],"REMOVABLE TWO-ARM UPPER CAP","TOP")
    offset=float(val("CAMERA_IDLER_CAP_POST_TANGENTIAL_OFFSET",14)); post_d=float(val("CAMERA_IDLER_CAP_POST_DIAMETER",10)); capw=float(val("CAMERA_IDLER_CAP_WIDTH",12)); armw=float(val("CAMERA_IDLER_CAP_ARM_WIDTH",6))
    ax2.add_patch(Circle((0,0),capw/2,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.1))
    for sign in (-1,1):
        ax2.add_patch(Rectangle((-armw/2,min(0,sign*offset)),armw,offset,facecolor="#f3c7aa",edgecolor=ORANGE,lw=0.9))
        ax2.add_patch(Circle((0,sign*offset),post_d/2,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
        ax2.add_patch(Circle((0,sign*offset),float(val("CAMERA_IDLER_CAP_SCREW_CLEARANCE",3.4))/2,facecolor=WHITE,edgecolor=PURPLE,lw=0.8))
    ax2.add_patch(Circle((0,0),bore/2,facecolor=WHITE,edgecolor=RED,lw=1.0))
    dim_v(ax2,-offset,offset,-15,-post_d/2,"2 * CAMERA_IDLER_CAP_POST_TANGENTIAL_OFFSET",PURPLE)
    dim_h(ax2,-armw/2,armw/2,-6,-8,"CAMERA_IDLER_CAP_ARM_WIDTH",ORANGE)
    leader(ax2,(0,offset),(32,10),"CAMERA_IDLER_CAP_SCREW_CLEARANCE\nCAMERA_IDLER_CAP_SCREW_HEAD_DIAMETER",PURPLE,"right")
    leader(ax2,(0,0),(31,0),"CAMERA_IDLER_SHAFT_RUNNING_BORE_DIAMETER",RED,"right")
    setup(ax2,-25,34,-24,26)

    note_box(fig,[0.525,0.275,0.41,0.195],"FIXED POSTS / INSERTS",
             ["Post: CAMERA_IDLER_CAP_POST_DIAMETER",
              "Insert: CAMERA_IDLER_CAP_INSERT_HOLE_DIAMETER / CAMERA_IDLER_CAP_INSERT_DEPTH",
              "Cap/head: CAMERA_IDLER_CAP_THICKNESS / CAMERA_IDLER_CAP_SCREW_HEAD_DIAMETER / CAMERA_IDLER_CAP_SCREW_HEAD_DEPTH",
              "Floor land: CAMERA_IDLER_SHAFT_FLOOR_CLEARANCE",
              "Collar: CAMERA_IDLER_SHAFT_TOP_COLLAR_DIAMETER / CAMERA_IDLER_SHAFT_TOP_COLLAR_HEIGHT / CAMERA_IDLER_SHAFT_TOP_COLLAR_CLEARANCE",
              "Wheel Z and direct-drive root/pocket controls are indexed in the dimension catalog."],PURPLE)

    ax3=panel(fig,[0.065,0.12,0.87,0.15],"LID-OFF SUPPORT-FREE ASSEMBLY / REVERSE FOR SERVICE","ASSEMBLY")
    preassemble=("upper cap onto printed post first;\nthen slide on purchased wheel" if direct else
                 "printed pinion + purchased wheel;\nshaft: CAMERA_IDLER_SHAFT_DIAMETER")
    steps=[
        ("1","WORM FIRST","install worm/shaft and\ntwo split journal caps"),
        ("2","CARRIER","reverse collision-safe path:\nupright, tilt through clearance,\nthen seat"),
        ("3","PREASSEMBLE",preassemble),
        ("4","LOWER / MESH","stack into blind journal; turn\nworm/carrier to phase teeth"),
        ("5","RETAIN",("fasten preloaded M3 cap;\nhold-down, camera + lid" if direct else
                         "M3 upper cap + top collar;\nhold-down, camera + lid")),
    ]
    for i,(number,verb,detail) in enumerate(steps):
        x=-92+i*46
        ax3.add_patch(FancyBboxPatch((x,-12),39,24,boxstyle="round,pad=0.4,rounding_size=2",
                                     facecolor=LIGHT,edgecolor=BLUE,lw=0.9))
        ax3.text(x+4,5,number,ha="center",va="center",fontsize=9,weight="bold",color=WHITE,
                 bbox=dict(boxstyle="circle,pad=0.25",fc=BLUE,ec=BLUE))
        ax3.text(x+10,6,verb,fontsize=7.4,weight="bold",color=BLUE,va="center")
        detail_size=4.9 if max(len(line) for line in detail.splitlines()) > 38 else 5.6
        ax3.text(x+4,-1,detail,fontsize=detail_size,color=INK,va="top")
        if i<4:
            ax3.add_patch(FancyArrowPatch((x+39,0),(x+45,0),arrowstyle="-|>",mutation_scale=8,color=GREEN,lw=1.0))
    setup(ax3,-98,138,-17,17)
    pdf.savefig(fig); plt.close(fig)


def page_carrier_guard(pdf):
    fig=new_sheet(
        10,
        "ROTATING CARRIER GUIDE & OPEN EYE MOUTH",
        "Camera guides and front datums remain while the direct shell mouth stays unobstructed through the full yaw sweep",
    )
    guide_h=float(val("CAMERA_CARRIER_GUIDE_HEIGHT",14)); guide_t=float(val("CAMERA_CARRIER_GUIDE_THICKNESS",5)); front_w=float(val("CAMERA_CARRIER_FRONT_STOP_WIDTH",14)); margin=float(val("CAMERA_CARRIER_FRONT_STOP_EYE_MOUTH_MARGIN",0.35)); yaw=float(val("ADJUSTABLE_CAMERA_YAW_RANGE_DEG",10))
    ax=panel(fig,[0.065,0.43,0.45,0.44],"GUIDE HEIGHT & CAMERA DATUM","SIDE")
    ax.add_patch(Rectangle((-44,0),88,3.2,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    ax.add_patch(Rectangle((-38,3.2),76,3.2,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    ax.add_patch(FancyBboxPatch((-35,6.4),70,51,boxstyle="round,pad=0,rounding_size=4",facecolor="#e1e5e8",edgecolor=INK,lw=1.0))
    for x in (-40,35):
        ax.add_patch(Rectangle((x,6.4),guide_t,guide_h,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.1))
    dim_v(ax,6.4,6.4+guide_h,-49,-40,"CAMERA_CARRIER_GUIDE_HEIGHT",ORANGE)
    dim_h(ax,35,35+guide_t,1,6.4,"CAMERA_CARRIER_GUIDE_THICKNESS",ORANGE)
    leader(ax,(-37.5,20),(-54,42),"guide belongs to carrier;\nno eye ring is generated",BLUE)
    leader(ax,(0,6.4),(-48,-4),"CAMERA_CARRIER_TRAY_THICKNESS",PURPLE)
    setup(ax,-60,62,-9,68)

    ax2=panel(fig,[0.54,0.43,0.395,0.44],"FRONT DATUM VS. OPEN EYE MOUTH","NORMAL / SECTION")
    opening=float(val("EYE_MOUTH_WIDTH",64)); opening_h=float(val("EYE_MOUTH_HEIGHT",52))
    ax2.add_patch(FancyBboxPatch((-opening/2,-opening_h/2),opening,opening_h,boxstyle=f"round,pad=0,rounding_size={val('EYE_MOUTH_CORNER_RADIUS',14.5)}",facecolor=WHITE,edgecolor=BLUE,lw=1.4))
    ax2.add_patch(Rectangle((-front_w/2,-21),front_w,5,facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    dim_h(ax2,-front_w/2,front_w/2,-31,-21,"CAMERA_CARRIER_FRONT_STOP_WIDTH",ORANGE)
    leader(ax2,(-31,-18),(-43,11),"direct mouth boundary",BLUE)
    leader(ax2,(front_w/2,-18),(40,-12),"CAMERA_CARRIER_FRONT_STOP_EYE_MOUTH_MARGIN",GREEN,"right")
    setup(ax2,-48,50,-38,38)

    ax3=panel(fig,[0.065,0.15,0.57,0.20],"FRONT DATUM THROUGH FULL YAW","TOP / PLAN")
    yaw_center = float(val("ADJUSTABLE_CAMERA_YAW_CENTER_DEG",0))
    yaw_low, yaw_high = yaw_center-yaw, yaw_center+yaw
    for angle,color,alpha in ((yaw_low,GRAY,0.14),(0,ORANGE,0.22),(yaw_high,GRAY,0.14)):
        ax3.add_patch(Polygon(rotated_rect(0,0,45,72,angle),closed=True,facecolor=color,alpha=alpha,edgecolor=color,lw=0.9))
        rad=math.radians(angle)
        cx=-22*math.cos(rad); cy=-22*math.sin(rad)
        ax3.add_patch(Rectangle((cx-front_w/2,cy-2.5),front_w,5,angle=angle,rotation_point="center",facecolor="#f3c7aa",edgecolor=ORANGE,lw=0.8))
    ax3.plot([-31,-31],[-48,48],color=BLUE,lw=2.0,ls="--")
    ax3.text(-34,42,"OPEN EYE-MOUTH PLANE",rotation=90,va="top",ha="right",color=BLUE,fontsize=7,weight="bold")
    ax3.add_patch(Arc((0,0),58,58,theta1=180+yaw_low,theta2=180+yaw_high,edgecolor=ORANGE,lw=1.1))
    ax3.text(-15,31,f"YAW {yaw_low:+g} TO {yaw_high:+g} DEG",color=ORANGE,
             fontsize=label_font_size("ADJUSTABLE_CAMERA_YAW_RANGE_DEG", 7.5),weight="bold")
    leader(ax3,(-22,0),(30,-35),"front datum is solved on flat body land\nand checked at every yaw sample",GREEN)
    setup(ax3,-48,55,-52,52)

    note_box(fig,[0.66,0.15,0.275,0.20],"PIVOT AND RIGHT REAR SPRING",
             [f"M3 x {C['CAMERA_CARRIER_RETAINER_INSERT_LENGTH']:g} insert flush in the post.",
              f"Printed ring first, then 3.2 x {C['CAMERA_CARRIER_RETAINER_WASHER_OD']:g} x {C['CAMERA_CARRIER_RETAINER_WASHER_THICKNESS']:g} mm washer.",
              f"Seat M3 x {C['CAMERA_CARRIER_RETAINER_SCREW_LENGTH']:g} button head. Check travel.",
              f"Spring wire {C['CAMERA_CARRIER_SPRING_WIRE_DIAMETER']:g} mm, OD {C['CAMERA_CARRIER_SPRING_OUTER_DIAMETER']:g} mm, free length {C['CAMERA_CARRIER_SPRING_FREE_LENGTH']:g} mm.",
              f"Check solid length <= {C['CAMERA_CARRIER_SPRING_MAX_SOLID_LENGTH']:g} mm before assembly."],GREEN)
    pdf.savefig(fig); plt.close(fig)


def page_fans(pdf):
    if C["FAN_MOUNT_MODE"] == "rear_wall_pair":
        return page_rear_fans(pdf)
    fan_mode=str(val("FAN_MOUNT_MODE","lid_single"))
    grille_lock_enabled=bool(val("LID_FAN_GRILLE_POSITIVE_RETENTION_ENABLED",True))
    fairing_retention_enabled=bool(val("LID_FAN_FAIRING_POSITIVE_RETENTION_ENABLED",True))
    cover_material=str(val("LID_FAN_COVER_MATERIAL_MODE","TPU"))
    grille_screw=f"M3x{float(val('LID_FAN_GRILLE_RETENTION_RECOMMENDED_SCREW_LENGTH',6.0)):g}"
    fairing_screw=f"M3x{float(val('LID_FAN_FAIRING_RETENTION_RECOMMENDED_SCREW_LENGTH',6.0)):g}"
    fig=new_sheet(11,"SELECTABLE FAN STATIONS & TWO-PIECE LID-FAN POD",
                  f"FAN_MOUNT_MODE={fan_mode}; swept rear tail, rounded tip and removable {cover_material} grille")
    ax=panel(fig,[0.065,0.40,0.52,0.47],"LID_PAIR: TWO STANDARD FANS","PLAN — NTS")
    # Normalized plan: the exact 40/60 mm frame, depth, opening, hub and hole
    # spacing come from fan_size_presets.py and scale together at build time.
    frame=52.0
    pair_gap=8.0
    pitch=frame+pair_gap
    spacing=42.0
    opening=45.0
    array_depth=2*frame+pair_gap
    ax.add_patch(FancyBboxPatch((-39,-array_depth/2-12),78,array_depth+24,
                                boxstyle="round,pad=0,rounding_size=12",
                                facecolor="#eee8f5",edgecolor=PURPLE,lw=1.5))
    # Swept rear silhouette in normalized plan; the top grille stays seated
    # above the rectangular fan envelope while the lower tip runs aft.
    tail=[]
    for sign in (1,-1):
        samples=range(31) if sign==1 else range(30,-1,-1)
        for index in samples:
            t=index/30
            x=(1-t)**3*25+3*(1-t)**2*t*62+3*(1-t)*t*t*80+t**3*80
            y=sign*((1-t)**3*(array_depth/2+12)+3*(1-t)**2*t*(array_depth/2+12)+3*(1-t)*t*t*10)
            tail.append((x,y))
    ax.add_patch(Polygon(tail,closed=True,facecolor="#eee8f5",edgecolor=PURPLE,lw=1.5))
    for cy in (-pitch/2,pitch/2):
        ax.add_patch(Rectangle((-frame/2,cy-frame/2),frame,frame,
                               facecolor=WHITE,edgecolor=INK,lw=1.1))
        ax.add_patch(Circle((0,cy),opening/2,facecolor="#e6f4eb",edgecolor=GREEN,lw=1.2))
        for sx in (-1,1):
            for sy in (-1,1):
                ax.add_patch(Circle((sx*spacing/2,cy+sy*spacing/2),1.7,
                                    facecolor=WHITE,edgecolor=PURPLE,lw=0.8))
        ax.add_patch(Rectangle((frame/2-4,cy-2.5),12,5,
                               facecolor=WHITE,edgecolor=ORANGE,lw=0.9))
    centerline(ax,(-46,0),(46,0))
    centerline(ax,(0,-76),(0,76))
    dim_h(ax,-frame/2,frame/2,-72,-array_depth/2,"LID_FAN_SIZE_MM (40 or 60)")
    dim_v(ax,-pair_gap/2,pair_gap/2,34,frame/2,
          "LID_FAN_PAIR_FRAME_GAP_MM",PURPLE)
    dim_h(ax,-spacing/2,spacing/2,pitch/2+8,pitch/2,
          "preset hole spacing",PURPLE)
    leader(ax,(opening/2,-pitch/2),(51,-47),"preset opening",GREEN,"right")
    leader(ax,(75,0),(95,20),"rounded rear tip\nTAIL_LENGTH / TIP_RADIUS",PURPLE,"right")
    leader(ax,(frame/2+4,pitch/2),(52,56),"one covered cable\ngroove per fan",ORANGE,"right")
    setup(ax,-62,100,-80,80)

    ax2=panel(fig,[0.61,0.47,0.325,0.40],f"{cover_material} FAN POD + SLIDE-IN GRILLE","SECTION")
    dome_rise=float(val("LID_FAN_COVER_DOME_RISE",5))
    ax2.add_patch(Rectangle((-52,0),104,4,facecolor="#ccebd7",edgecolor=GREEN,lw=1.1))
    ax2.add_patch(Rectangle((-28,4),56,12,facecolor="#d9dee2",edgecolor=INK,lw=1.0))
    ax2.add_patch(Circle((0,10),8,facecolor="#f3f5f6",edgecolor=GRAY,lw=0.9))
    ax2.add_patch(Polygon([(-40,4),(-33,22),(-29,22),(-28,4)],closed=True,
                          facecolor="#d5d9dc",edgecolor=PURPLE,lw=1.0))
    ax2.add_patch(Polygon([(29,22),(33,22),(58,5),(60,4),(55,4),(28,19)],closed=True,
                          facecolor="#d5d9dc",edgecolor=PURPLE,lw=1.0))
    if grille_lock_enabled:
        # One rear-edge M3 lock clamps the removable grille to a floor-rooted
        # fairing boss; remove it from above before sliding the grille.
        ax2.add_patch(Rectangle((-35,4),7,17,facecolor="#d5d9dc",
                                edgecolor=PURPLE,lw=0.9))
        ax2.plot([-31.5,-31.5],[16,25],color=INK,lw=1.2)
        ax2.add_patch(Rectangle((-34.5,24),6,2,
                                facecolor=INK,edgecolor=INK,lw=0.8))
    dome_x=[-30+60*index/48 for index in range(49)]
    dome_z=[21+dome_rise*(1-(x/30)**2) for x in dome_x]
    ax2.plot(dome_x,dome_z,color=PURPLE,lw=2.1)
    ax2.plot([-30,30],[21,21],color=PURPLE,lw=1.3)
    # A small localized curved blister shields the high-to-low cable turn.
    ax2.add_patch(FancyBboxPatch((29,3),9,18,boxstyle="round,pad=0,rounding_size=4",
                                 facecolor="#d5d9dc",edgecolor=PURPLE,lw=1.0))
    ax2.add_patch(Rectangle((25,-1),8,6,facecolor=WHITE,edgecolor=ORANGE,lw=1.0))
    ax2.plot([27,34,34,29,20],[14,12,8,3,1],color=ORANGE,lw=2.0,solid_capstyle="round")
    for x in (-15,0,15):
        ax2.add_patch(FancyArrowPatch((x,15),(x,31),arrowstyle="-|>",mutation_scale=9,color=GREEN,lw=1.0))
    leader(ax2,(0,21+dome_rise),(0,44),"LID_FAN_COVER_DOME_RISE",PURPLE,"center")
    leader(ax2,(-38,5),(-54,35),"thin shell",PURPLE)
    leader(ax2,(34,12),(58,31),"covered cable turn",ORANGE,"right")
    leader(ax2,(-10,21),(-10,-3),"flat-bottomed grille",PURPLE,"center")
    if grille_lock_enabled:
        leader(ax2,(-31.5,24),(-58,28),"M3 grille lock",ORANGE)
    setup(ax2,-61,65,-8,49)

    note_box(fig,[0.065,0.16,0.25,0.24],"SELECTABLE HARDWARE",
             ["Modes: rear_wall_pair, lid_single, or lid_pair.",
              "lid_pair: two equal 40 or 60 mm fans.",
              "Pair bridge: LID_FAN_PAIR_FRAME_GAP_MM.",
              "Standards: fan_size_presets.py."],GREEN)
    note_box(fig,[0.335,0.16,0.25,0.17],"POD / AIRFLOW",
             ["LID_FAN_COVER_MATERIAL_MODE selects TPU or RIGID.",
              "LID_MATERIAL_MODE defaults to vibration-damping TPU.",
              "LID_FAN_COVER_SPOKE_COUNT / SPOKE_WIDTH",
              "LID_FAN_COVER_RING_WIDTH / CENTER_HUB_DIAMETER",
              "LID_FAN_COVER_MAX_BLOCKED_AREA_RATIO guards open area."],PURPLE)
    grille_retention_notes=(
        [f"One top {grille_screw} screw locks grille to a floor-rooted rear boss.",
         "Allen key service: remove grille screw, then slide grille forward."]
        if grille_lock_enabled
        else ["Grille screw lock disabled; rail detents provide friction retention.",
              "Slide the grille forward to remove it from the rails."]
    )
    fairing_retention_notes=(
        ["Four floor-rooted ribs retain the fairing.",
         f"Two {fairing_screw} Allen screws clamp ribs into blind lid pilots."]
        if fairing_retention_enabled
        else ["Fairing screw lock disabled; full-height ribs provide friction retention."]
    )
    note_box(fig,[0.61,0.16,0.325,0.24],"RETENTION / SERVICE / CORD",
             [*fairing_retention_notes,
              *grille_retention_notes,
              "Thumbscrew access zones remain clear.",
              "Fairing: supports under tail; grille: flat, no supports.",
              "Pass loose PWM plugs through airflow openings before fan placement.",
              f"Rear tail length {mm('LID_FAN_FAIRING_TAIL_LENGTH',52)}; tip radius {mm('LID_FAN_FAIRING_TAIL_TIP_RADIUS',8)}."],ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_rear_fans(pdf):
    fig=new_sheet(None,f"TWO REAR {C['REAR_FAN_FRAME_SIZE']:g} MM INTAKE FANS / CLOSED ROOF",
                  "Air enters at the rear, passes over the camera bodies, and exits around both lens housings")
    ax=panel(fig,[0.065,0.40,0.56,0.47],"FAN MOUNTING PATTERN","REAR (+X), NTS")
    frame=C["REAR_FAN_FRAME_SIZE"]
    spacing=C["REAR_FAN_MOUNT_SPACING"]
    z=C["REAR_FAN_CENTER_Z"]
    centers = configured_rear_fan_centers()
    for y in centers:
        ax.add_patch(Rectangle((y-frame/2,z-frame/2),frame,frame,facecolor=LIGHT,edgecolor=GREEN))
        ax.add_patch(Circle((y,z),C["REAR_FAN_AIR_OPENING_DIAMETER"]/2,facecolor=WHITE,edgecolor=GREEN))
        for sy in (-1,1):
            for sz in (-1,1):
                ax.add_patch(Circle((y+sy*spacing/2,z+sz*spacing/2),C["REAR_FAN_MOUNT_HOLE_DIAMETER"]/2,
                                    facecolor=WHITE,edgecolor=PURPLE))
    dim_h(ax,centers[-1]-spacing/2,centers[-1]+spacing/2,8,z-spacing/2,"REAR_FAN_MOUNT_SPACING",PURPLE)
    setup(ax,min(centers)-frame/2-10,max(centers)+frame/2+10,0,80)
    ax2=panel(fig,[0.65,0.40,0.285,0.47],"INTERNAL FAN AND AIRFLOW","SIDE, NTS")
    outer=40.0
    pad_depth=C["REAR_FAN_INSERT_DEPTH"]+C["REAR_FAN_INSERT_BACKING_THICKNESS"]
    inner=outer-pad_depth
    gasket=C["FAN_GASKET_THICKNESS"]
    fan_back=inner-gasket-C["REAR_FAN_DEPTH"]
    ax2.add_patch(Rectangle((outer-C["BODY_WALL_THICKNESS"],0),C["BODY_WALL_THICKNESS"],70,facecolor=LIGHT,edgecolor=BLUE))
    ax2.add_patch(Rectangle((inner,z-C["REAR_FAN_PAD_SIZE"]/2),pad_depth,C["REAR_FAN_PAD_SIZE"],facecolor=LIGHT,edgecolor=BLUE))
    ax2.add_patch(Rectangle((inner-gasket,z-frame/2),gasket,frame,facecolor=PURPLE,edgecolor=PURPLE))
    ax2.add_patch(Rectangle((fan_back,z-frame/2),C["REAR_FAN_DEPTH"],frame,facecolor="#e5e8e9",edgecolor=GREEN))
    for hole_z in (z-spacing/2,z+spacing/2):
        pilot=C["REAR_FAN_INSERT_HOLE_DIAMETER"]
        ax2.add_patch(Rectangle((outer-C["REAR_FAN_INSERT_DEPTH"],hole_z-pilot/2),C["REAR_FAN_INSERT_DEPTH"],pilot,facecolor=WHITE,edgecolor=PURPLE,lw=0.6))
        ax2.add_patch(Rectangle((inner,hole_z-1.7),C["REAR_FAN_INSERT_BACKING_THICKNESS"],3.4,facecolor=WHITE,edgecolor=PURPLE,lw=0.6))
    ax2.add_patch(Rectangle((-20,15),15,43,facecolor=LIGHT,edgecolor=INK))
    ax2.add_patch(FancyArrowPatch((55,z),(0,z),arrowstyle="-|>",mutation_scale=16,color=GREEN))
    ax2.text(-18,63,"CAMERA",fontsize=7)
    ax2.text(43,63,"INSERTS\nFROM OUTSIDE",fontsize=6,ha="center",color=PURPLE)
    ax2.add_patch(FancyArrowPatch((53,58),(40,z+spacing/2),arrowstyle="-|>",mutation_scale=9,color=PURPLE))
    ax2.annotate(f"{pad_depth:g} mm pad",xy=((inner+outer)/2,12.5),xytext=(5,4),fontsize=6,color=BLUE,arrowprops=dict(arrowstyle="->",color=BLUE))
    setup(ax2,-26,62,0,80)
    note_box(fig,[0.065,0.16,0.42,0.19],"INSTALLATION",[
        f"Two {frame:g} x {frame:g} x {C['REAR_FAN_DEPTH']:g} mm fans, mounted inside.",
        f"Four M3 x 5 mm inserts per fan, installed from OUTSIDE; {spacing:g} mm centers.",
        f"Pilot {C['REAR_FAN_INSERT_HOLE_DIAMETER']:g} x {C['REAR_FAN_INSERT_DEPTH']:g} mm; backing {C['REAR_FAN_INSERT_BACKING_THICKNESS']:g} mm.",
        f"Opening diameter {C['REAR_FAN_AIR_OPENING_DIAMETER']:g} mm; centers at Z={z:g} mm.",
        "Both fans blow into the case. The top has no fan or fan opening.",
        "Screws enter from inside through the fan and gasket into the outside-loaded inserts.",
    ],GREEN)
    note_box(fig,[0.515,0.16,0.42,0.19],"COOLING LIMITS",[
        f"Under-camera air gap remains {C['CAMERA_FLOOR_CLEARANCE']:g} mm.",
        "Final mesh checks fan fit and unobstructed camera-face rays through the yaw range.",
        "These are geometric checks, not CFD or a measured cooling rating.",
        "Verify temperatures and audio noise during sustained recording with the actual fans.",
        "Optional acoustic cassette is disabled to minimize the case.",
    ],BLUE)
    pdf.savefig(fig); plt.close(fig)


def page_acoustic(pdf):
    fig=new_sheet(12,"OPTIONAL BAFFLED ACOUSTIC CASSETTE",
                  "A removable tortuous-path cassette blocks direct fan-to-microphone line of sight; no separate microphone blocker is used")
    ax=panel(fig,[0.065,0.40,0.57,0.47],"DIVIDED INLETS, PLENUM, BAFFLES & OUTLETS","FLOW PLAN")
    # rear is right; cameras/front at left
    ax.add_patch(Rectangle((58,-65),14,130,facecolor="#dcebdd",edgecolor=GREEN,lw=1.2))
    for y in (-39,39):
        ax.add_patch(Rectangle((38,y-18),20,36,facecolor="#dbe8f3",edgecolor=BLUE,lw=1.0))
        ax.add_patch(FancyArrowPatch((72,y),(45,y),arrowstyle="-|>",mutation_scale=10,color=GREEN,lw=1.2))
    ax.add_patch(Rectangle((-28,-64),66,128,facecolor="#e8f0f6",edgecolor=BLUE,lw=1.2))
    # six alternating baffles: three per path
    for y0,sign in ((-52,1),(0,-1)):
        for i in range(3):
            x=24-i*20
            yy=y0+26
            if (i+sign)%2:
                ax.add_patch(FancyBboxPatch((x-2,yy-23),4,34,boxstyle="round,pad=0,rounding_size=2",
                                            facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
            else:
                ax.add_patch(FancyBboxPatch((x-2,yy-11),4,34,boxstyle="round,pad=0,rounding_size=2",
                                            facecolor="#f3c7aa",edgecolor=ORANGE,lw=1.0))
    for y in (-36,36):
        path=[(38,y),(22,y+12),(5,y-10),(-13,y+10),(-40,y)]
        ax.add_patch(FancyArrowPatch(path=mpl.path.Path(path,[1,3,3,3,3]),arrowstyle="-|>",
                                     mutation_scale=10,color=GREEN,lw=1.5))
        ax.add_patch(Rectangle((-44,y-15),16,30,facecolor="#dcebdd",edgecolor=GREEN,lw=1.0))
    dim_h(ax,38,58,68,65,f"INLET DEPTH {mm('FAN_ACOUSTIC_DIVIDED_INLET_DEPTH',16)}")
    dim_h(ax,-28,38,-76,-64,f"PLENUM DEPTH\n{mm('FAN_ACOUSTIC_PLENUM_DEPTH',30)}")
    leader(ax,(2,-15),(-13,-56),f"six baffles; {mm('FAN_ACOUSTIC_BAFFLE_THICKNESS',2)} thick",ORANGE)
    leader(ax,(-36,36),(-76,60),f"broad outlet height {mm('FAN_ACOUSTIC_OUTLET_HEIGHT',41)}",GREEN)
    leader(ax,(24,54),(72,60),"direct acoustic line of sight blocked",RED,"right")
    setup(ax,-85,85,-88,88)

    ax2=panel(fig,[0.66,0.48,0.275,0.39],"REAR MIC — CAMERA BACK","")
    w=float(cam("BODY_WIDTH",78)); h=float(cam("BODY_HEIGHT",51)); inset=float(val("CAMERA_REAR_MIC_BACK_PANEL_EDGE_INSET",5))
    ax2.add_patch(FancyBboxPatch((-w/2,-h/2),w,h,boxstyle="round,pad=0,rounding_size=4",
                                 facecolor="#e1e5e8",edgecolor=INK,lw=1.2))
    ax2.add_patch(Rectangle((-29,-17),58,34,facecolor="#27323b",edgecolor=INK,lw=0.7))
    mic=(-w/2+inset,-h/2+inset)
    ax2.add_patch(Circle(mic,2.3,facecolor=RED,edgecolor=INK,lw=0.7))
    dim_h(ax2,-w/2,mic[0],-h/2-10,-h/2,"CAMERA_REAR_MIC_BACK_PANEL_EDGE_INSET",RED)
    dim_v(ax2,-h/2,mic[1],-w/2-10,-w/2,"CAMERA_REAR_MIC_BACK_PANEL_EDGE_INSET",RED)
    leader(ax2,mic,(5,-39),"rear mic: bottom-left\nwhen viewed from back",RED)
    ax2.text(0,33,"NO LOCAL BLOCKER",ha="center",color=BLUE,weight="bold",fontsize=8)
    setup(ax2,-57,58,-46,45)

    note_box(fig,[0.065,0.18,0.27,0.15],"CASSETTE GEOMETRY",
             [f"wall = {mm('FAN_ACOUSTIC_WALL_THICKNESS',2)}",
              f"baffle width / nose radius = {mm('FAN_ACOUSTIC_BAFFLE_WIDTH',34)} / {mm('FAN_ACOUSTIC_NOSE_RADIUS',5)}",
              f"fan gap = {mm('FAN_ACOUSTIC_FAN_GAP',8)}",
              f"side expansion = {mm('FAN_ACOUSTIC_PLENUM_SIDE_EXPANSION',10)}"],BLUE)
    note_box(fig,[0.355,0.18,0.28,0.15],"FLOW TARGETS",
             ["minimum total throat: FAN_ACOUSTIC_MIN_TOTAL_THROAT_AREA",
              "minimum per path: FAN_ACOUSTIC_MIN_PER_CAMERA_PATH_AREA",
              "maximum imbalance: FAN_ACOUSTIC_MAX_PATH_IMBALANCE",
              f"outlet plume half-angle = {deg('FAN_ACOUSTIC_OUTLET_PLUME_HALF_ANGLE_DEG',8)}"],GREEN)
    note_box(fig,[0.66,0.18,0.275,0.23],"ACOUSTIC INTENT",
             ["The bottom-left microphone point is used for ray checks.",
              "Alternating rounded baffles prevent a straight fan-to-mic path.",
              "Broad side/bottom outlets retain cooling cross-section.",
              "The cassette is removable for service.",
              "No separate mic blocker/deflector is part of this design."],ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_nut(pdf):
    fig=new_sheet(13,"RECESSED ANGLED BOTTOM CAPTIVE-NUT MOUNT",
                  "The full pole enters the flat case bottom; a continuous 3 mm floor-rooted plinth supports the tilted backing roof and captive-nut boss")
    ax=panel(fig,[0.065,0.43,0.47,0.44],"PREFERRED FLOOR LOCATION (BEFORE AUTO SEARCH)","BOTTOM / PLAN, NTS")
    depth=float(val("BODY_DEPTH",233.661)); width=float(val("BODY_WIDTH",180)); frac=float(val("BOTTOM_MOUNT_HOLE_FRONT_TO_BACK_FRACTION",0.5))
    outline=soft_triangle(depth,width,0.75,0.55)
    ax.add_patch(Polygon(outline,closed=True,facecolor="#edf4f7",edgecolor=BLUE,lw=1.3))
    x=-depth/2+frac*depth; y=0.0
    od=float(val("BOTTOM_MOUNT_NUT_HOLDER_OUTER_DIAMETER",24)); hole=float(val("BOTTOM_MOUNT_HOLE_DIAMETER",6.8))
    tilt=float(val("BOTTOM_MOUNT_FORWARD_TILT_DEG",20)); tilt_rad=math.radians(tilt)
    post_d=float(val("BOTTOM_MOUNT_POST_DIAMETER",31.75)); post_clearance=float(val("BOTTOM_MOUNT_POST_RECESS_DIAMETER_CLEARANCE",0.5)); seat_margin=float(val("BOTTOM_MOUNT_POST_SEAT_EDGE_MARGIN",1.0)); seat_r=post_d/2+seat_margin
    access_r=(post_d+post_clearance)/2; seat_axis=seat_r*math.tan(abs(tilt_rad)); seat_center_x=x+seat_axis*math.sin(tilt_rad)
    backing=float(val("BOTTOM_MOUNT_RECESSED_SEAT_BACKING_THICKNESS",4.0)); support_wall=float(val("BOTTOM_MOUNT_RECESSED_SUPPORT_WALL_THICKNESS",3.0)); support_r=access_r+support_wall; support_floor_r=access_r/math.cos(abs(tilt_rad))+support_wall; support_top_axis=seat_axis+backing; support_center_x=x+support_top_axis*math.sin(tilt_rad)
    ax.add_patch(Circle((x,y),support_floor_r,facecolor="#dcebdd",edgecolor=GREEN,lw=1.0))
    support_plan=[(support_center_x+support_r*math.cos(tilt_rad)*math.cos(a),y+support_r*math.sin(a)) for a in [2*math.pi*i/72 for i in range(72)]]
    ax.add_patch(Polygon(support_plan,closed=True,facecolor="#ccebd7",edgecolor=GREEN,lw=1.3))
    seat_plan=[(seat_center_x+seat_r*math.cos(tilt_rad)*math.cos(a),y+seat_r*math.sin(a)) for a in [2*math.pi*i/72 for i in range(72)]]
    ax.add_patch(Polygon(seat_plan,closed=True,facecolor="#ccebd7",edgecolor=GREEN,lw=1.3))
    access_plan=[(x+access_r/math.cos(tilt_rad)*math.cos(a),y+access_r*math.sin(a)) for a in [2*math.pi*i/72 for i in range(72)]]
    ax.add_patch(Polygon(access_plan,closed=True,facecolor=WHITE,edgecolor=INK,lw=1.0))
    ax.add_patch(Circle((x,y),od/2,facecolor="#dcebdd",edgecolor=GREEN,lw=1.3))
    ax.add_patch(Circle((x,y),hole/2,facecolor=WHITE,edgecolor=INK,lw=1.0))
    centerline(ax,(-depth/2-8,0),(depth/2+8,0))
    dim_h(ax,-depth/2,x,-width/2-18,-width/2,"BOTTOM_MOUNT_HOLE_FRONT_TO_BACK_FRACTION")
    leader(ax,(x,y),(x+25,y+28),"Y = 0: exact left/right centerline",BLUE,"left")
    leader(ax,(seat_center_x+seat_r*math.cos(tilt_rad),y),(132,48),
           "BOTTOM_MOUNT_POST_DIAMETER\n+ 2 x BOTTOM_MOUNT_POST_SEAT_EDGE_MARGIN",GREEN,"right")
    leader(ax,(x+hole/2,y),(132,18),
           "BOTTOM_MOUNT_NUT_HOLDER_OUTER_DIAMETER\nBOTTOM_MOUNT_HOLE_DIAMETER",BLUE,"right")
    setup(ax,-depth/2-25,depth/2+30,-width/2-28,width/2+28)

    ax2=panel(fig,[0.56,0.43,0.375,0.44],"SUPPORTED RECESS + NUT","FORWARD SECTION / DETAIL")
    nut_af=float(val("BOTTOM_MOUNT_NUT_ACROSS_FLATS",11.11)); nut_t=float(val("BOTTOM_MOUNT_NUT_THICKNESS",5.56)); lip_h=float(val("BOTTOM_MOUNT_NUT_SNAP_LIP_HEIGHT",1.5)); lip_p=float(val("BOTTOM_MOUNT_NUT_SNAP_LIP_PROJECTION",0.4))
    bottom_t=float(val("BOTTOM_THICKNESS",3.2)); overlap=0.2
    nut_seat=seat_axis+backing
    holder_base=nut_seat-overlap
    holder_top=nut_seat+nut_t+float(val("BOTTOM_MOUNT_NUT_THICKNESS_TOLERANCE",0.3))+float(val("BOTTOM_MOUNT_NUT_SNAP_LIP_RETENTION_CLEARANCE",0.35))+lip_h
    def p(plane,axis): return (plane*math.cos(tilt_rad)+axis*math.sin(tilt_rad),-plane*math.sin(tilt_rad)+axis*math.cos(tilt_rad))
    def local_box(half_width,axis0,axis1): return [p(-half_width,axis0),p(half_width,axis0),p(half_width,axis1),p(-half_width,axis1)]
    post_end=seat_axis-24
    seat_left,seat_right=p(-seat_r,seat_axis),p(seat_r,seat_axis)
    ax2.add_patch(Rectangle((-35,0),70,bottom_t,facecolor="#cce0ec",edgecolor=BLUE,lw=1.0))
    support_left,support_right=p(-support_r,support_top_axis),p(support_r,support_top_axis)
    ax2.add_patch(Polygon([(-support_floor_r,0),(support_floor_r,0),support_right,support_left],closed=True,facecolor="#ccebd7",edgecolor=GREEN,lw=1.2))
    ax2.add_patch(Polygon(local_box(post_d/2,post_end,seat_axis),closed=True,facecolor="#d8e0e5",edgecolor=GRAY,lw=1.0))
    ax2.add_patch(Polygon(local_box(od/2,holder_base,holder_top),closed=True,facecolor="#dcebdd",edgecolor=GREEN,lw=1.2))
    ax2.add_patch(Polygon(local_box(nut_af/2,nut_seat,nut_seat+nut_t),closed=True,facecolor="#d8b66a",edgecolor=INK,lw=1.0,hatch="///"))
    ax2.add_patch(Polygon(local_box(hole/2,post_end-1,holder_top+1),closed=True,facecolor=WHITE,edgecolor=INK,lw=0.7))
    snap_axis=nut_seat+nut_t+float(val("BOTTOM_MOUNT_NUT_THICKNESS_TOLERANCE",0.3))+float(val("BOTTOM_MOUNT_NUT_SNAP_LIP_RETENTION_CLEARANCE",0.35))
    for sign in (-1,1):
        root=sign*nut_af/2
        pts=[p(root,snap_axis),p(root+sign*3.5,snap_axis),p(root+sign*3.5,snap_axis+lip_h),p(root-sign*lip_p,snap_axis+0.2)]
        ax2.add_patch(Polygon(pts,closed=True,facecolor="#f3c7aa",edgecolor=ORANGE,lw=0.9))
    centerline(ax2,p(0,post_end-2),p(0,holder_top+3))
    ax2.plot([seat_left[0],seat_right[0]],[seat_left[1],seat_right[1]],color=GREEN,lw=1.8)
    ax2.add_patch(Arc((0,0),18,18,theta1=90-abs(tilt),theta2=90,edgecolor=ORANGE,lw=1.1))
    leader(ax2,p(0,holder_top),(25,27),"BOTTOM_MOUNT_FORWARD_TILT_DEG",ORANGE,"right")
    leader(ax2,seat_left,(-39,-13),"recessed seat OD = post diameter + 2 x edge margin",GREEN,"right")
    leader(ax2,support_right,(29,6),"continuous floor-rooted 3 mm support wall",GREEN,"right")
    leader(ax2,p(nut_af/2,nut_seat+nut_t/2),(27,17),"press-fit nut + six snap lips",ORANGE,"right")
    leader(ax2,p(0,seat_axis-12),(-39,-34),"nominal 1.25-inch vertical post",GRAY,"right")
    setup(ax2,-43,45,-43,33)

    note_box(fig,[0.065,0.18,0.285,0.17],"ANGLE + PLACEMENT",
             ["Mount axis is fixed on the exact left/right centerline",
              "Auto search moves the preferred station to clear hardware.",
              f"Flat mount: rim may join a bracket post; boss edge overlap <= {mm('BOTTOM_MOUNT_NUT_POST_MAX_EDGE_OVERLAP',0.4)}.",
              f"forward case tilt on vertical post = {deg('BOTTOM_MOUNT_FORWARD_TILT_DEG',20)}",
              f"edge clearance = {mm('BOTTOM_MOUNT_HOLE_EDGE_CLEARANCE',3)}",
              "The exterior bottom remains on the flat Z=0 print plane."],BLUE)
    note_box(fig,[0.37,0.18,0.265,0.17],"RECESSED POST INTERFACE",
             [f"post diameter = {mm('BOTTOM_MOUNT_POST_DIAMETER',31.75)} (1.25 in)",
              f"recess diameter clearance = {mm('BOTTOM_MOUNT_POST_RECESS_DIAMETER_CLEARANCE',0.5)}",
              f"seat edge margin = {mm('BOTTOM_MOUNT_POST_SEAT_EDGE_MARGIN',1)}",
              f"seat diameter = {post_d+2*seat_margin:.2f} mm",
              "The circular contact face is normal to the bolt axis."],GREEN)
    note_box(fig,[0.655,0.18,0.28,0.17],"CAPTIVE NUT + RETENTION",
             [f"pocket interference = {mm('BOTTOM_MOUNT_NUT_PRESS_INTERFERENCE',0.15,2)}",
              f"recess backing = {mm('BOTTOM_MOUNT_RECESSED_SEAT_BACKING_THICKNESS',4)}",
              f"support wall = {mm('BOTTOM_MOUNT_RECESSED_SUPPORT_WALL_THICKNESS',3.0)}",
              f"minimum holder wall = {mm('BOTTOM_MOUNT_NUT_HOLDER_MIN_WALL',4)}",
              f"retention clearance = {mm('BOTTOM_MOUNT_NUT_SNAP_LIP_RETENTION_CLEARANCE',0.35,2)}"],ORANGE)
    pdf.savefig(fig); plt.close(fig)


def page_keystone(pdf):
    fig=new_sheet(14,"BOTTOM KEYSTONE SNAP HOUSINGS",
                  "Optional and disabled by default: complete Python-generated sleeves, adjustable fit-clearance ramps, and a standalone test-coupon STL")
    ax=panel(fig,[0.065,0.43,0.47,0.44],"CONFIGURABLE HOUSING CORNER CLUSTER","BOTTOM / PLAN")
    depth=190; width=145; outline=soft_triangle(depth,width,0.75,0.55)
    ax.add_patch(Polygon(outline,closed=True,facecolor="#edf4f7",edgecolor=BLUE,lw=1.3))
    count=int(val("BOTTOM_KEYSTONE_COUNT",3)); spacing=float(val("BOTTOM_KEYSTONE_CENTER_SPACING",30))
    ox=float(val("BOTTOM_KEYSTONE_SOCKET_OUTER_X",17.7)); oy=float(val("BOTTOM_KEYSTONE_SOCKET_OUTER_Y",25.0)); wall=float(val("BOTTOM_KEYSTONE_SOCKET_WALL_THICKNESS",1.5))
    front_lower=float(val("BOTTOM_KEYSTONE_SOCKET_FRONT_LOWER_RAIL_PROJECTION",1.35)); rear_lower=float(val("BOTTOM_KEYSTONE_SOCKET_REAR_LOWER_RAIL_PROJECTION",3.25)); rear_run=float(val("BOTTOM_KEYSTONE_SOCKET_REAR_LOWER_RAMP_RUN",1.0))
    ix=ox-2*wall; opening_y=oy-2*wall-front_lower-rear_lower-rear_run
    opening_center_y=(wall+front_lower+(oy-wall-rear_lower-rear_run))/2-oy/2
    x=62; y0=50
    for i in range(count):
        y=y0-i*spacing
        ax.add_patch(Rectangle((x-ox/2,y-oy/2),ox,oy,facecolor="#e8dff3",edgecolor=PURPLE,lw=1.1))
        ax.add_patch(Rectangle((x-ix/2,y+opening_center_y-opening_y/2),ix,opening_y,facecolor=WHITE,edgecolor=INK,lw=0.8))
        ax.text(x,y,str(i+1),ha="center",va="center",fontsize=7,color=PURPLE,weight="bold")
    dim_v(ax,y0-(count-1)*spacing,y0,90,x+ox/2,"BOTTOM_KEYSTONE_CENTER_SPACING",PURPLE)
    dim_h(ax,x-ox/2,x+ox/2,-68,-61,"BOTTOM_KEYSTONE_SOCKET_OUTER_X")
    leader(ax,(x+ox/2,y0+oy/2),(98,66),"BOTTOM_KEYSTONE_REAR_EDGE_INSET /\nBOTTOM_KEYSTONE_SIDE_EDGE_INSET",BLUE,"right")
    setup(ax,-105,108,-85,85)

    ax2=panel(fig,[0.56,0.43,0.375,0.44],"ASYMMETRIC SNAP HOUSING","CENTER Y/Z SECTION")
    socket_h=float(val("BOTTOM_KEYSTONE_SOCKET_HEIGHT",9.75)); lower_h=float(val("BOTTOM_KEYSTONE_SOCKET_LOWER_RAIL_HEIGHT",1.5)); lower_tip=float(val("BOTTOM_KEYSTONE_SOCKET_REAR_LOWER_RAMP_TIP_HEIGHT",0.5)); upper_depth=float(val("BOTTOM_KEYSTONE_SOCKET_UPPER_LIP_DEPTH",1.5)); nose_h=float(val("BOTTOM_KEYSTONE_SOCKET_UPPER_LIP_NOSE_HEIGHT",0.5)); upper_proj=float(val("BOTTOM_KEYSTONE_SOCKET_UPPER_LIP_PROJECTION",1.35)); upper_run=float(val("BOTTOM_KEYSTONE_SOCKET_UPPER_RAMP_RUN",1.0))
    front_inner=-oy/2+wall; rear_inner=oy/2-wall; front_tip=front_inner+front_lower; rear_platform=rear_inner-rear_lower; rear_tip=rear_platform-rear_run; front_upper_tip=front_inner+upper_proj; rear_upper_tip=rear_inner-upper_proj; front_upper_top=front_upper_tip-upper_run; rear_upper_top=rear_upper_tip+upper_run; upper_under=socket_h-upper_depth; nose_top=upper_under+nose_h
    cavity=[(front_inner,upper_under),(front_upper_tip,upper_under),(front_upper_tip,nose_top),(front_upper_top,socket_h),(front_upper_tip,socket_h),(rear_upper_tip,socket_h),(rear_upper_top,socket_h),(rear_upper_tip,nose_top),(rear_upper_tip,upper_under),(rear_inner,upper_under),(rear_inner,lower_h),(rear_platform,lower_h),(rear_tip,lower_tip),(rear_tip,0),(front_tip,0),(front_tip,lower_h),(front_inner,lower_h)]
    ax2.add_patch(Rectangle((-oy/2,0),oy,socket_h,facecolor="#e8dff3",edgecolor=PURPLE,lw=1.1))
    ax2.add_patch(Polygon(cavity,closed=True,facecolor=WHITE,edgecolor=INK,lw=1.0))
    body_h=float(val("BOTTOM_KEYSTONE_INTERNAL_BODY_HEIGHT",30)); module_top=float(val("BOTTOM_THICKNESS",3.2))+body_h; body_y=float(val("BOTTOM_KEYSTONE_INTERNAL_BODY_Y",25))
    ax2.add_patch(Rectangle((-body_y/2,socket_h),body_y,module_top-socket_h,facecolor="#d9dde1",edgecolor=INK,lw=0.8,alpha=0.55))
    ax2.plot([-20,20],[0,0],color=ORANGE,lw=1.5)
    ax2.text(22,0,"Z = 0 exterior / flush",va="center",fontsize=7.7,color=ORANGE,weight="bold")
    dim_v(ax2,0,socket_h,-18,-oy/2,"BOTTOM_KEYSTONE_SOCKET_HEIGHT",PURPLE)
    dim_h(ax2,-oy/2,oy/2,module_top+3,module_top,"BOTTOM_KEYSTONE_SOCKET_OUTER_Y")
    leader(ax2,(front_upper_tip,nose_top),(34,18),"upper retaining lip +\nconfigurable snap ramp",PURPLE,"right")
    leader(ax2,(rear_platform,lower_h),(35,8),"rear locating rail +\neased support-free lead-in",GREEN,"right")
    setup(ax2,-22,43,-4,39)

    ax3=panel(fig,[0.065,0.18,0.47,0.18],"HOUSING FACE GEOMETRY","BOTTOM")
    ax3.add_patch(Rectangle((-ox/2,-oy/2),ox,oy,facecolor="#e8dff3",edgecolor=PURPLE,lw=1.1))
    ax3.add_patch(Rectangle((-ix/2,opening_center_y-opening_y/2),ix,opening_y,facecolor=WHITE,edgecolor=INK,lw=1.0))
    dim_h(ax3,-ox/2,ox/2,-18,-oy/2,"BOTTOM_KEYSTONE_SOCKET_OUTER_X")
    dim_v(ax3,-oy/2,oy/2,29,ox/2,"BOTTOM_KEYSTONE_SOCKET_OUTER_Y")
    dim_h(ax3,-ix/2,ix/2,14,opening_center_y+opening_y/2,"derived inner clear X",PURPLE)
    leader(ax3,(-ox/2+wall/2,0),(-21,10),"BOTTOM_KEYSTONE_SOCKET_WALL_THICKNESS",BLUE,"right")
    setup(ax3,-25,44,-31,31)

    note_box(fig,[0.56,0.18,0.375,0.18],"PYTHON-GENERATED COMPLETE HOUSING",
             ["No imported STL or machine-specific asset path is used.",
              f"outer housing = {mm('BOTTOM_KEYSTONE_SOCKET_OUTER_X',17.7)} x {mm('BOTTOM_KEYSTONE_SOCKET_OUTER_Y',25)} x {mm('BOTTOM_KEYSTONE_SOCKET_HEIGHT',9.75)}",
              f"side wall = {mm('BOTTOM_KEYSTONE_SOCKET_WALL_THICKNESS',1.5)}; base clearance = {mm('BOTTOM_KEYSTONE_SOCKET_BASE_CLEARANCE',0.1,2)}",
              f"Test coupon STL plate = {mm('BOTTOM_KEYSTONE_TEST_COUPON_SIZE_X',44)} x {mm('BOTTOM_KEYSTONE_TEST_COUPON_SIZE_Y',44)}.",
              "Tune snap projection/run values after coupon prints; ramps stay support-free."],PURPLE)
    pdf.savefig(fig); plt.close(fig)


def page_index(pdf):
    direct=direct_purchased_wheel_drive()
    sector_drive_teeth_name="CAMERA_IDLER_TEETH" if direct else "CAMERA_IDLER_PINION_TEETH"
    sector_clearance_name=(
        "CAMERA_IDLER_DIRECT_SECTOR_MESH_CENTER_CLEARANCE"
        if direct else "CAMERA_IDLER_SECTOR_MESH_CENTER_CLEARANCE"
    )
    groups=[
        ("SHELL / TAPER",[
            ("Overall plan envelope","BODY_WIDTH / BODY_DEPTH"),
            ("Vertical envelope","BODY_HEIGHT / BASE_HEIGHT"),
            ("Rounded-triangle nose character","FOOTPRINT_TRIANGULARITY"),
            ("Rear width target scale","REAR_WIDTH_TAPER_SCALE"),
            ("Width / height taper start","REAR_WIDTH_TAPER_START_FRACTION / REAR_HEIGHT_TAPER_START_FRACTION"),
            ("Rear roof reduction","REAR_HEIGHT_REDUCTION"),
            ("Taper keep-out / run / slope","REAR_TAPER_PROTECTED_MARGIN / REAR_TAPER_MIN_RUN / REAR_TAPER_MAX_SLOPE_DEG"),
            ("Auto-fit support-free rear label","REAR_WALL_LABEL_ENABLED / REAR_WALL_LABEL_TEXT / REAR_WALL_LABEL_DEPTH / REAR_WALL_LABEL_BEVEL_DEPTH / REAR_WALL_LABEL_SIDE_MARGIN / REAR_WALL_LABEL_BOTTOM_MARGIN / REAR_WALL_LABEL_TOP_MARGIN / REAR_WALL_LABEL_MAX_WRAP_ANGLE_DEG"),
        ]),
        ("OPTICS / CAMERA",[
            ("Camera-axis half separation","CAMERA_HALF_ANGLE_DEG"),
            ("Eye mouth width / height / radius","EYE_MOUTH_WIDTH / EYE_MOUTH_HEIGHT / EYE_MOUTH_CORNER_RADIUS"),
            ("Forward solver / fixed-camera advance","CAMERA_FORWARD_PLACEMENT_MODE / CAMERA_FIXED_INDEPENDENT_FORWARD_ADVANCE_ENABLED"),
            ("Adjustable-camera forward clearance","ADJUSTABLE_EYE_FORWARD_CLEARANCE_OFFSET"),
            ("Mouth relief / front datum depth","EYE_ADJUSTABLE_BODY_RELIEF_DEPTH / EYE_FRONT_DATUM_DEPTH"),
            ("Floor gap / lower datum width","CAMERA_FLOOR_CLEARANCE / CAMERA_FRONT_STOP_FLOOR_DATUM_WIDTH"),
            ("Upper contact width / height / gusset","CAMERA_FRONT_STOP_UPPER_CONTACT_WIDTH / CAMERA_FRONT_STOP_UPPER_CONTACT_HEIGHT / CAMERA_FRONT_STOP_UPPER_GUSSET_PRINT_ANGLE_DEG"),
        ]),
        ("LID / RETENTION",[
            ("Lid plate thickness","LID_THICKNESS"),
            ("Locating lip depth / thickness / fit","LID_LIP_DEPTH / LID_LIP_THICKNESS / LID_LIP_CLEARANCE"),
            ("Base / lid materials and TPU pilot","CASE_BODY_MATERIAL_MODE / LID_MATERIAL_MODE / CASE_BODY_TPU_M3_PILOT_DIAMETER / CASE_BODY_TPU_M3_PILOT_MAX_DEPTH"),
            ("Main-body fastener post diameter","FASTENER_POST_DIAMETER"),
            ("Rigid heat-insert pilot diameter / depth","HEAT_INSERT_HOLE_DIAMETER / HEAT_INSERT_HOLE_DEPTH"),
            ("Hidden front anchor depths","LID_FRONT_ANCHOR_RIGID_SLOT_DEPTH / LID_FRONT_ANCHOR_TPU_SLOT_DEPTH / LID_FRONT_ANCHOR_EXTERIOR_SKIN"),
            ("Hidden front tab strength","LID_FRONT_ANCHOR_RIGID_TAB_WIDTH / LID_FRONT_ANCHOR_TPU_TAB_WIDTH / LID_FRONT_ANCHOR_RIGID_TAB_THICKNESS / LID_FRONT_ANCHOR_TPU_TAB_THICKNESS"),
            ("Lid screw shank clearance","LID_SCREW_CLEARANCE_DIAMETER"),
            ("Thumbscrew/socket-head sink diameter / depth","LID_SCREW_HEAD_COUNTERBORE_DIAMETER / LID_SCREW_HEAD_COUNTERBORE_DEPTH"),
            ("Post spacing / edge / camera keep-out","FASTENER_POST_MIN_CENTER_SPACING / FASTENER_POST_EDGE_CLEARANCE / FASTENER_POST_CAMERA_CLEARANCE"),
        ]),
        ("DRIVETRAIN / CARRIER",[
            ("Worm system enable / topology","CAMERA_CARTRIDGE_WORM_ENABLED / CAMERA_IDLER_SECTOR_DRIVE_STYLE"),
            ("Worm length / thread / plain hub","CAMERA_WORM_LENGTH / CAMERA_WORM_THREADED_LENGTH / CAMERA_WORM_PLAIN_HUB_LENGTH"),
            ("Horizontal shaft / printed journal","CAMERA_WORM_SHAFT_DIAMETER / CAMERA_WORM_PLAIN_BUSHING_BORE_DIAMETER"),
            ("Vertical shaft / printed journal","CAMERA_IDLER_SHAFT_DIAMETER / CAMERA_IDLER_SHAFT_RUNNING_BORE_DIAMETER"),
            ("Worm-wheel pitch-center distance (derived)","CAMERA_GEAR_MODULE / CAMERA_WORM_DIAMETER_QUOTIENT / CAMERA_IDLER_TEETH / CAMERA_WORM_IDLER_MESH_CENTER_CLEARANCE"),
            ("Wheel-sector pitch-center distance (derived)",f"CAMERA_GEAR_MODULE / {sector_drive_teeth_name} / CAMERA_GEAR_EQUIVALENT_TEETH / {sector_clearance_name}"),
            ("Carrier guide / front-stop margin","CAMERA_CARRIER_GUIDE_HEIGHT / CAMERA_CARRIER_FRONT_STOP_EYE_MOUTH_MARGIN"),
        ]),
        ("FANS / ACOUSTICS",[
            ("Fan mounting mode / lid array","FAN_MOUNT_MODE / LID_FAN_SIZE_MM / LID_FAN_PAIR_FRAME_GAP_MM / LID_FAN_DEPTH_MM / LID_FAN_MOUNT_SPACING_MM"),
            ("Swept fan fairing / domed grille","LID_FAN_FAIRING_TAIL_LENGTH / LID_FAN_FAIRING_TAIL_TIP_RADIUS / LID_FAN_COVER_MATERIAL_MODE / LID_FAN_FAIRING_BOTTOM_X_MARGIN / LID_FAN_FAIRING_BOTTOM_Y_MARGIN / LID_FAN_FAIRING_TOP_X_MARGIN / LID_FAN_FAIRING_TOP_Y_MARGIN / LID_FAN_FAIRING_MAX_SOLID_VOLUME / LID_FAN_GRILLE_EDGE_MARGIN / LID_FAN_COVER_DOME_RISE"),
            ("Slide rails / snap detents","LID_FAN_GRILLE_RAIL_OVERHANG / LID_FAN_GRILLE_RAIL_FRONT_ENTRY_CLEARANCE / LID_FAN_GRILLE_RAIL_REAR_OVERTRAVEL / LID_FAN_GRILLE_SLIDE_CLEARANCE / LID_FAN_GRILLE_VERTICAL_CLEARANCE / LID_FAN_GRILLE_RIGID_DETENT_PROTRUSION / LID_FAN_GRILLE_TPU_DETENT_PROTRUSION / LID_FAN_GRILLE_DETENT_RADIUS"),
            ("Fairing screw retention / friction / access","LID_FAN_FAIRING_POSITIVE_RETENTION_ENABLED / LID_FAN_FAIRING_RETENTION_RECOMMENDED_SCREW_LENGTH / LID_FAN_FAIRING_RETENTION_TPU_PILOT_DIAMETER / LID_FAN_FAIRING_RETENTION_RIGID_PILOT_DIAMETER / LID_FAN_COVER_RIGID_RETENTION_PROTRUSION / LID_FAN_COVER_TPU_RETENTION_PROTRUSION / LID_FAN_COVER_THUMBSCREW_ACCESS_DIAMETER"),
            ("Grille positive lock","LID_FAN_GRILLE_POSITIVE_RETENTION_ENABLED / LID_FAN_GRILLE_RETENTION_RECOMMENDED_SCREW_LENGTH / LID_FAN_GRILLE_RETENTION_TPU_PILOT_DIAMETER / LID_FAN_GRILLE_RETENTION_RIGID_PILOT_DIAMETER / LID_FAN_GRILLE_RETENTION_PILOT_DEPTH / LID_FAN_GRILLE_RETENTION_SCREW_LENGTH_TOLERANCE / LID_FAN_GRILLE_RETENTION_PILOT_DEPTH_TOLERANCE / LID_FAN_GRILLE_RETENTION_GRILLE_THICKNESS_TOLERANCE / LID_FAN_GRILLE_RETENTION_BOSS_DIAMETER / LID_FAN_GRILLE_RETENTION_BUTTRESS_WIDTH / LID_FAN_GRILLE_RETENTION_MIN_SHELL_CONNECTION_WIDTH / LID_FAN_GRILLE_RETENTION_PAD_DIAMETER / LID_FAN_GRILLE_RETENTION_FAN_FRAME_CLEARANCE"),
            ("Direct lid-fan cord route","LID_FAN_CABLE_OUTER_DIAMETER / LID_FAN_CABLE_SLOT_AIR_OPENING_OVERLAP / LID_FAN_CABLE_SLOT_OUTSET / LID_FAN_CABLE_SLOT_CLEARANCE / LID_FAN_CABLE_BEND_RADIUS"),
            ("Fan pad / hardware frame","REAR_FAN_PAD_SIZE / REAR_FAN_FRAME_SIZE"),
            ("Symmetric center offset / center height","REAR_FAN_CENTERLINE_OFFSET / REAR_FAN_CENTER_Z"),
            ("Mount-hole spacing / air opening","REAR_FAN_MOUNT_SPACING / REAR_FAN_AIR_OPENING_DIAMETER"),
            ("Pad side / local-wall alignment","REAR_FAN_PAD_INSIDE / REAR_FAN_ALIGN_TO_LOCAL_WALL"),
            ("Acoustic cassette enable","FAN_ACOUSTIC_ATTENUATOR_ENABLED"),
            ("Baffle thickness / width / outlet","FAN_ACOUSTIC_BAFFLE_THICKNESS / FAN_ACOUSTIC_BAFFLE_WIDTH / FAN_ACOUSTIC_OUTLET_HEIGHT"),
            ("Microphone edge inset / outlet plume","CAMERA_REAR_MIC_BACK_PANEL_EDGE_INSET / FAN_ACOUSTIC_OUTLET_PLUME_HALF_ANGLE_DEG"),
        ]),
        ("BOTTOM INTERFACES",[
            ("Mount front-to-back station","BOTTOM_MOUNT_HOLE_FRONT_TO_BACK_FRACTION"),
            ("Forward case tilt on vertical post","BOTTOM_MOUNT_FORWARD_TILT_DEG"),
            ("Recessed post / clearance / support","BOTTOM_MOUNT_POST_DIAMETER / BOTTOM_MOUNT_POST_RECESS_DIAMETER_CLEARANCE / BOTTOM_MOUNT_POST_SEAT_EDGE_MARGIN / BOTTOM_MOUNT_RECESSED_SEAT_BACKING_THICKNESS / BOTTOM_MOUNT_RECESSED_SUPPORT_WALL_THICKNESS"),
            ("Through-hole diameter","BOTTOM_MOUNT_HOLE_DIAMETER"),
            ("Nut thread / across-flats / thickness","BOTTOM_MOUNT_NUT_THREAD_DIAMETER / BOTTOM_MOUNT_NUT_ACROSS_FLATS / BOTTOM_MOUNT_NUT_THICKNESS"),
            ("Nut-holder outer diameter / wall","BOTTOM_MOUNT_NUT_HOLDER_OUTER_DIAMETER / BOTTOM_MOUNT_NUT_HOLDER_MIN_WALL"),
            ("Keystone count / spacing","BOTTOM_KEYSTONE_COUNT / BOTTOM_KEYSTONE_CENTER_SPACING"),
            ("Keystone housing outer X / Y / Z","BOTTOM_KEYSTONE_SOCKET_OUTER_X / BOTTOM_KEYSTONE_SOCKET_OUTER_Y / BOTTOM_KEYSTONE_SOCKET_HEIGHT"),
            ("Keystone housing wall / clearance","BOTTOM_KEYSTONE_SOCKET_WALL_THICKNESS / BOTTOM_KEYSTONE_SOCKET_BASE_CLEARANCE"),
            ("Keystone locating rails / snap lips","BOTTOM_KEYSTONE_SOCKET_*_RAIL_* / BOTTOM_KEYSTONE_SOCKET_UPPER_*"),
        ]),
    ]
    if len(groups) != QUICK_REFERENCE_PAGE_COUNT:
        raise RuntimeError(
            f"Quick-reference plan drift: {len(groups)} groups for "
            f"{QUICK_REFERENCE_PAGE_COUNT} planned pages"
        )
    subtitle=("Descriptions are paired with exact CONFIG variable names—search for the blue name in "
              "hockeymon_small_camera_case_blender.py")
    for page_offset,(title,rows) in enumerate(groups):
        fig=new_sheet(None,f"MAJOR PARAMETER QUICK REFERENCE — {title}",subtitle)
        ax=fig.add_axes([0.065,0.115,0.87,0.755]); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle="round,pad=0.012,rounding_size=0.02",
                                    transform=ax.transAxes,facecolor="#fbfdfe",edgecolor=GRID,lw=0.9))
        ax.add_patch(Rectangle((0,0.88),1,0.12,transform=ax.transAxes,facecolor=BLUE,edgecolor="none"))
        ax.text(0.025,0.94,title,transform=ax.transAxes,va="center",fontsize=11.0,weight="bold",color=WHITE)
        row_height=0.88/max(len(rows),1)
        for row,(description,variable_names) in enumerate(rows):
            y_top=0.88-row*row_height
            yy=y_top-row_height/2
            if row%2==0:
                ax.add_patch(Rectangle((0.012,y_top-row_height),0.976,row_height,
                                       transform=ax.transAxes,facecolor="#f5f9fb",edgecolor="none"))
            ax.text(0.025,yy,description,transform=ax.transAxes,fontsize=7.2,color=GRAY,va="center")
            wrapped=textwrap.wrap(variable_names,width=78,break_long_words=False,break_on_hyphens=False)
            ax.text(0.36,yy,"\n".join(wrapped),transform=ax.transAxes,fontsize=7.4,
                    color=BLUE,va="center",weight="bold",linespacing=1.18)
            ax.plot([0.025,0.975],[y_top-row_height,y_top-row_height],
                    transform=ax.transAxes,color=GRID,lw=0.45)
        fig.text(0.065,0.097,
                 f"Quick-reference feature {page_offset + 1}/{QUICK_REFERENCE_PAGE_COUNT}; use the alphabetical index for the complete inventory.",
                 fontsize=6.4,color=GRAY)
        pdf.savefig(fig)
        plt.close(fig)


def check_pdf_sync():
    """Fail if the generated guide does not match its model/generator inputs."""
    if not OUTPUT_PDF.is_file():
        raise RuntimeError(f"Missing generated dimension guide: {OUTPUT_PDF}")
    pdf_data = OUTPUT_PDF.read_bytes()
    expected = f"source-{SOURCE_HASH}".encode("ascii")
    if expected not in pdf_data:
        raise RuntimeError(
            f"Stale dimension guide: {OUTPUT_PDF.name} does not contain {expected.decode()}. "
            "Regenerate it with `make dim-pdf`."
        )
    if not pdf_data.rstrip().endswith(b"%%EOF"):
        raise RuntimeError(f"Incomplete dimension guide: {OUTPUT_PDF.name} has no PDF EOF marker")
    page_count = len(re.findall(rb"/Type\s*/Page\b", pdf_data))
    if page_count != TOTAL_SHEETS:
        raise RuntimeError(
            f"Incomplete dimension guide: {OUTPUT_PDF.name} has {page_count} page objects; "
            f"expected {TOTAL_SHEETS}. Regenerate it with `make dim-pdf`."
        )
    print(f"Synchronized {OUTPUT_PDF} source={SOURCE_HASH}")


def main():
    global CURRENT_SHEET
    CURRENT_SHEET = 0
    DRAWN_DIMENSION_IDENTITIES.clear()
    INDEXED_DIMENSION_IDENTITIES.clear()
    UNDERSIZED_NOTE_BOXES.clear()
    temporary_handle = tempfile.NamedTemporaryFile(
        prefix=f".{OUTPUT_PDF.stem}.",
        suffix=".pdf.tmp",
        dir=OUTPUT_PDF.parent,
        delete=False,
    )
    temporary_path = Path(temporary_handle.name)
    temporary_handle.close()
    try:
        with PdfPages(temporary_path, metadata={
            "Title":"HockeyMON Small Cam Case Exhaustive Configuration Dimension Guide",
            "Author":"Generated from hockeymon_small_camera_case_blender.py",
            "Subject":"Exhaustive parametric configuration engineering diagrams",
            "Keywords":f"HockeyMON Small GoPro MISSION 1 CAD dimensions configuration source-{SOURCE_HASH}",
        }) as pdf:
            page_cover(pdf)
            page_contents(pdf)
            for build_page in (
                page_body,page_rear_battery,page_optics,page_vertical,page_lid,page_retention,
                page_worm,page_idler_gears,page_idler_assembly,page_carrier_guard,
                page_fans,page_acoustic,page_nut,page_keystone,page_index,
            ):
                build_page(pdf)
            page_dimension_catalog(pdf)
            page_variable_index(pdf)
            page_coverage_report(pdf)
        if CURRENT_SHEET != TOTAL_SHEETS:
            raise RuntimeError(
                f"Generated {CURRENT_SHEET} sheets, but the document plan requires {TOTAL_SHEETS}"
            )
        if UNDERSIZED_NOTE_BOXES:
            details = ", ".join(
                f"{title} ({font_size:.2f} pt)"
                for title, font_size in UNDERSIZED_NOTE_BOXES
            )
            raise RuntimeError(
                "Engineering note boxes below the 6.0 pt readability floor: " + details
            )
        temporary_path.replace(OUTPUT_PDF)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
    print(
        f"Wrote {OUTPUT_PDF} sheets={TOTAL_SHEETS} "
        f"dimensions={len(DIMENSION_ENTRIES)} features={len(FEATURE_SECTIONS)} "
        f"source={SOURCE_HASH} missing=0"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-sync",
        action="store_true",
        help="verify that the existing PDF matches both model sources and this generator",
    )
    args = parser.parse_args()
    if args.check_sync:
        check_pdf_sync()
    else:
        main()
