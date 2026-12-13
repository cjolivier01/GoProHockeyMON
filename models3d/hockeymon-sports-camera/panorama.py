"""Write an angular coverage diagram; this is geometry, not lens calibration."""

from html import escape


def coverage(hfov, axes):
    views = sorted((axis - hfov / 2, axis + hfov / 2) for axis in axes)
    overlap = max(0, min(v[1] for v in views) - max(v[0] for v in views))
    span = max(v[1] for v in views) - min(v[0] for v in views)
    return views, overlap, span


def write_diagram(path, hfov, axes, vfov, pupil_recess, pupil_radius, focus_allowance):
    views, overlap, span = coverage(hfov, axes)
    items = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="500" viewBox="0 0 1100 500">',
             '<rect width="1100" height="500" fill="#12212b"/>']
    def text(x, y, body, size=18, fill="#e7eef3", anchor="start"):
        items.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" '
                     f'text-anchor="{anchor}" font-family="sans-serif">{escape(body)}</text>')
    def x(angle):
        return 550 + angle * 4.4
    text(48, 45, "B0251 + LN056 / TWO-CAMERA PANORAMA", 27)
    text(48, 78, f"Design crop: {hfov:g}° horizontal × {vfov:g}° vertical per camera. Stock 75° lens must be replaced.")
    for angle in range(-100, 101, 20):
        items.append(f'<path d="M{x(angle)} 115V325" stroke="#3a4b57"/>')
        text(x(angle), 348, f"{angle}°", 16, anchor="middle")
    for row, ((lo, hi), color, title) in enumerate(zip(views, ("#e59b38", "#538cdc"), ("Fixed", "Adjustable"))):
        y = 130 + row * 75
        items.append(f'<rect x="{x(lo)}" y="{y}" width="{(hi-lo)*4.4}" height="50" rx="5" fill="{color}"/>')
        text(x((lo+hi)/2), y + 32, f"{title} / axis {(lo+hi)/2:g}°", 20, "#101820", "middle")
    lo, hi = max(v[0] for v in views), min(v[1] for v in views)
    items.append(f'<rect x="{x(lo)}" y="280" width="{overlap*4.4}" height="35" rx="4" fill="#5fc2a1"/>')
    text(550, 304, f"{overlap:g}° shared", 17, "#101820", "middle")
    text(48, 390, f"Combined span: {span:g}°  •  Overlap: {100*overlap/hfov:.1f}% of each camera view (minimum requested: 25%).", 20)
    text(48, 428, f"Ray-check assumptions: pupil ≤{pupil_recess:g} mm behind lens front; radius ≤{pupil_radius:g} mm; focus ±{focus_allowance:g} mm.", 16)
    text(48, 456, "Actual usable FOV after capture cropping and distortion correction requires a real-camera calibration.", 17, "#ffd99b")
    text(48, 481, "Angles are relative to the case centerline; distant-scene coverage only. Near subjects introduce parallax.", 15)
    items.append('</svg>')
    path.write_text('\n'.join(items) + '\n')
