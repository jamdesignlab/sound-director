"""Draw the timing comparison for any material and take in the measurement table."""
import argparse
from html import escape
import json
from pathlib import Path

from score import counts


def draw(row):
    label = escape(row["material"].title())
    targets = row["targets"]
    primary = row["primary"]
    duration = 8
    left, right = 295, 1198

    def x(t):
        return round(left + t * (right - left) / duration, 2)

    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1430 417" role="img" aria-labelledby="t d">',
        f'<title id="t">{label}, take {row["take"]}. Supplied contact times and measured attacks</title>',
        '<desc id="d">Shaded bands show the fifty millisecond tolerance on each side of a supplied mark. Each dot is one measured attack.</desc>',
        '<rect width="1430" height="417" rx="19" fill="#121411"/>',
        '<g font-family="Helvetica,Arial,sans-serif" fill="#faf7ee">',
        f'<text x="42" y="53" font-size="32" font-weight="bold">{label} · Take {row["take"]}</text>',
        '<text x="1385" y="52" text-anchor="end" font-size="23" fill="#c7c5b9">Detected attacks · ±50 ms window</text>',
    ]
    for t in targets:
        elements.append(f'<rect x="{x(t-.05)}" y="91" width="{x(.1)-left:.2f}" height="246" fill="#3c4642"/>')
    for i, (arm, name, color) in enumerate((
            ("target", "Supplied marks", "#f6f4ed"), ("raw", "Unedited Sound", "#ffb56d"),
            ("skill", "Sound Director", "#71e2c4"), ("independent", "Independent edit", "#b0c8f5"))):
        y = 114 + 67*i
        dots = targets if arm == "target" else primary[arm]
        score = f"{len(targets)} marks" if arm == "target" else f"{counts(targets,dots,.05)['tp']} / {len(targets)}"
        elements.extend([
            f'<text x="42" y="{y+8}" font-size="25" fill="{color}">{name}</text>',
            f'<path d="M{left} {y}H{right}" stroke="#797c70" stroke-opacity=".65"/>',
            f'<text x="1385" y="{y+9}" text-anchor="end" font-size="26" fill="{color}">{score}</text>',
        ])
        for t in dots:
            if i == 0:
                elements.append(f'<path d="M{x(t)} {y-12}v24" stroke="{color}" stroke-width="4"/>')
            else:
                elements.append(f'<circle cx="{x(t)}" cy="{y}" r="8" fill="{color}"/>')
    for s in range(duration+1):
        elements.append(f'<text x="{x(s)}" y="380" text-anchor="middle" font-size="22" fill="#c7c5b9">{s} s</text>')
    return "\n".join(elements + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("material")
    parser.add_argument("take", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = Path(__file__).with_name("timing.json")
    for item in json.loads(source.read_text()):
        if item["material"] == args.material and item["take"] == args.take:
            with args.output.open("x", encoding="utf8") as out:
                out.write(draw(item))
            break
    else:
        parser.error("No such material and take")
