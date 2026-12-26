"""Extract label-sized targets and their printed dimensions from plan SVGs.

The label hit box is a UI affordance. It deliberately makes no assertion
about the floor area or the location of a wall.
"""
from dataclasses import dataclass
import re
from xml.etree import ElementTree as ET


# Match complete two-axis annotations. Ignore scales, isolated dimensions,
# overall dimensions, page numbers and numeric text buried inside prose.
AXIS = r"""\d+(?:\.\d+)?(?:\s*(?:['′](?:[ -]*\d+["″])?|ft|m))?"""
SIZE = re.compile(rf"({AXIS}\s*[x×]\s*{AXIS})(?:\s+(zone|clear|garage))?", re.I)
STATION = re.compile(r"translate\(\s*([.\d-]+)[, ]+([.\d-]+)\)\s+scale\(([.\d]+)\s+[-.\d]+\)")
ROOM = re.compile(
    r"\b(bedroom|living|kitchen|breakfast|dining|primary|bath|ensuite|utility|pantry|office|"
    r"workshop|laundry|study|foyer|entry|storage|shower|wc|garage|atrium|courtyard|"
    r"mudroom|dressing|stair|deck|patio|terrace|hall|lounge|pool|closet|toilet|mechanical)\b",
    re.I,
)


@dataclass(frozen=True)
class Label:
    text: str
    x: float
    y: float
    size: float
    anchor: str


def labels(group):
    """Read ordinary text and Matplotlib's commented, outlined glyph groups."""
    children = list(group)
    for index, node in enumerate(children):
        if node.tag is ET.Comment:
            if not group.get("id", "").startswith("text_") or index + 1 == len(children):
                continue
            pose = STATION.fullmatch(children[index + 1].get("transform", ""))
            if pose:
                x, y, scale = map(float, pose.groups())
                yield Label(node.text.strip(), x, y, 100 * scale, "start")
            continue
        # Unsupported coordinate systems must not create misplaced targets.
        if node.get("transform") or node.tag.endswith("defs"):
            continue
        if node.tag.split("}")[-1] != "text":
            yield from labels(node)
            continue
        try:
            x, y, size = (float(node.get(key, "")) for key in ("x", "y", "font-size"))
        except ValueError:
            continue
        yield Label(" ".join("".join(node.itertext()).split()), x, y, size,
                    node.get("text-anchor", "start"))


def target(label, title, dimensions, bounds):
    left, top, width, height = bounds
    text_width = len(label.text) * label.size * .61
    cx = label.x + (text_width / 2 if label.anchor == "start" else 0)
    cy = label.y - label.size * .35
    w, h = max(text_width + label.size, width * .028), max(label.size * 1.8, height * .032)
    x, y = (cx - w / 2 - left) / width, (cy - h / 2 - top) / height
    if x < 0 or y < 0 or x + w / width > 1 or y + h / height > 1:
        return None
    item = dict(x=x, y=y, w=w / width, h=h / height, title=title)
    if dimensions:
        item["dimensions"] = dimensions
        item["description"] = "Concept dimensions as printed on this sheet."
    return item


def room_index(entries, bounds):
    """Join a schedule to numbered markers, never to an inferred room extent."""
    for index, entry in enumerate(entries[:-1]):
        value = entries[index + 1].text
        if not SIZE.fullmatch(value):
            continue
        named = re.fullmatch(r"(\d{2})\s+(.+)", entry.text)
        if named:
            number, room = named.groups()
        elif (index > 0 and re.fullmatch(r"\d{2}", entries[index - 1].text)
              and abs(entries[index - 1].y - entry.y) < entry.size):
            number, room = entries[index - 1].text, entry.text
        else:
            continue
        markers = [label for label in entries[:index] if label.text == number
                   and label.x < entry.x - 3 * entry.size]
        if len(markers) == 1:
            yield target(markers[0], room, value, bounds)


def caption_targets(entries, bounds):
    """Read centered room names and immediately adjacent dimension lines."""
    for index, label in enumerate(entries):
        text = label.text
        if label.anchor != "middle" or not ROOM.search(text):
            continue
        if len(text) > 34:
            continue
        measurement = SIZE.fullmatch(text)
        dimensions = ""
        if measurement and (measurement[2] or "").lower() == "garage":
            text, dimensions = "Garage", measurement[1]
        elif text[0].isdigit() or not text.isupper():
            continue
        elif index + 1 < len(entries):
            below = entries[index + 1]
            if (abs(below.x - label.x) < 1 and 0 < below.y - label.y <= label.size * 2
                    and SIZE.fullmatch(below.text)):
                dimensions = below.text
        yield target(label, text.title() if text != "WC" else text, dimensions, bounds)


def inspect_svg(path):
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.parse(path, parser).getroot()
    if root.get("viewBox"):
        bounds = tuple(map(float, root.get("viewBox").replace(",", " ").split()))
    else:
        bounds = (0, 0, float(root.get("width")), float(root.get("height")))
    if len(bounds) != 4 or min(bounds[2:]) <= 0:
        raise ValueError(f"Invalid canvas in {path}")
    entries = list(labels(root))
    hits = list(room_index(entries, bounds)) or list(caption_targets(entries, bounds))
    return bounds[2:], [hit for hit in hits if hit]
