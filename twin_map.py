import cv2
import numpy as np
import time
import config

FONT      = cv2.FONT_HERSHEY_SIMPLEX
FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX

ROWS = config.GRID_ROWS
COLS = config.GRID_COLS

# ──────────────────────────────────────────
# Zone styles
# ──────────────────────────────────────────
ZONES = {

    "danger": {
        "color":    (0, 35, 200),
        "glow":     (0, 60, 255),
        "label":    "DANGER",
        "sublabel": "Heavy Blockage",
        "icon":     "!!",
    },

    "safe": {
        "color":    (20, 160, 40),
        "glow":     (0, 210, 80),
        "label":    "SAFE PATH",
        "sublabel": "Entry Possible",
        "icon":     ">>",
    },

    "unstable": {
        "color":    (0, 160, 210),
        "glow":     (0, 215, 255),
        "label":    "UNSTABLE",
        "sublabel": "Proceed Caution",
        "icon":     "~~",
    },

    "survivor": {
        "color":    (140, 0, 180),
        "glow":     (200, 0, 255),
        "label":    "SURVIVOR",
        "sublabel": "Human Detected",
        "icon":     "**",
    },
}

# ──────────────────────────────────────────
# Zone logic
# ──────────────────────────────────────────
def get_zone_status(
    row,
    col,
    detections,
    fh,
    fw,
    fire=False
):

    # Fire detected → everything danger
    if fire:
        return "danger"

    zone_h = fh // ROWS
    zone_w = fw // COLS

    x1_zone = col * zone_w
    y1_zone = row * zone_h

    x2_zone = x1_zone + zone_w
    y2_zone = y1_zone + zone_h

    has_survivor = False
    has_debris   = False

    for det in detections:

        # New detection format
        if isinstance(det, dict):

            dx1, dy1, dx2, dy2 = det["box"]

            cls = det.get("label", "person")

        else:
            continue

        overlap_x = (
            dx1 < x2_zone and
            dx2 > x1_zone
        )

        overlap_y = (
            dy1 < y2_zone and
            dy2 > y1_zone
        )

        if overlap_x and overlap_y:

            if cls == "person":
                has_survivor = True
            else:
                has_debris = True

    if has_survivor:
        return "survivor"

    elif has_debris:
        return "danger"

    else:
        return "safe"

# ──────────────────────────────────────────
# Main digital twin renderer
# ──────────────────────────────────────────
def draw_twin_map(
    frame,
    detections,
    fire=False
):

    h, w = frame.shape[:2]

    twin = np.full(
        (h, w, 3),
        (14, 14, 20),
        dtype=np.uint8
    )

    cw = w // config.GRID_COLS
    ch = h // config.GRID_ROWS

    # ──────────────────────────────────────
    # Grid rendering
    # ──────────────────────────────────────
    for row in range(config.GRID_ROWS):

        for col in range(config.GRID_COLS):

            zone = get_zone_status(
                row,
                col,
                detections,
                h,
                w,
                fire
            )

            info = ZONES[zone]

            x1 = col * cw + 4
            y1 = row * ch + 4

            x2 = x1 + cw - 8
            y2 = y1 + ch - 8

            # Fill
            cv2.rectangle(
                twin,
                (x1, y1),
                (x2, y2),
                info["color"],
                -1
            )

            # Dark overlay
            overlay = twin.copy()

            cv2.rectangle(
                overlay,
                (x1, y1 + (ch // 2)),
                (x2, y2),
                (0, 0, 0),
                -1
            )

            cv2.addWeighted(
                overlay,
                0.35,
                twin,
                0.65,
                0,
                twin
            )

            # Border glow
            cv2.rectangle(
                twin,
                (x1, y1),
                (x2, y2),
                info["glow"],
                2
            )

            # Icon
            cv2.putText(
                twin,
                info["icon"],
                (x1 + 12, y1 + 32),
                FONT_BOLD,
                0.9,
                (255, 255, 255),
                2
            )

            # Main label
            lw = cv2.getTextSize(
                info["label"],
                FONT_BOLD,
                0.7,
                2
            )[0][0]

            cx_text = x1 + (
                (cw - 8 - lw) // 2
            )

            cv2.putText(
                twin,
                info["label"],
                (cx_text, y1 + ch // 2),
                FONT_BOLD,
                0.7,
                (255, 255, 255),
                2
            )

            # Sublabel
            sw = cv2.getTextSize(
                info["sublabel"],
                FONT,
                0.42,
                1
            )[0][0]

            cx_sub = x1 + (
                (cw - 8 - sw) // 2
            )

            cv2.putText(
                twin,
                info["sublabel"],
                (cx_sub, y1 + ch // 2 + 24),
                FONT,
                0.42,
                (200, 200, 200),
                1
            )

            # Survivor pulse animation
            if zone == "survivor":

                cx_c = (x1 + x2) // 2
                cy_c = (y1 + y2) // 2

                t = int(time.time() * 3) % 3

                for r in range(3):

                    rad = (
                        18 +
                        r * 10 +
                        t * 4
                    )

                    cv2.circle(
                        twin,
                        (cx_c, cy_c - 30),
                        rad,
                        (200, 100, 255),
                        1
                    )

            # Grid coordinate
            coord = f"[{chr(65 + col)}{row + 1}]"

            cv2.putText(
                twin,
                coord,
                (x2 - 44, y2 - 10),
                FONT,
                0.38,
                (180, 180, 180),
                1
            )

    # ──────────────────────────────────────
    # Outer border
    # ──────────────────────────────────────
    cv2.rectangle(
        twin,
        (0, 0),
        (w - 1, h - 1),
        (0, 180, 255),
        1
    )

    # ──────────────────────────────────────
    # Fire warning banner
    # ──────────────────────────────────────
    if fire:

        overlay = twin.copy()

        cv2.rectangle(
            overlay,
            (0, 0),
            (w, 42),
            (0, 0, 255),
            -1
        )

        cv2.addWeighted(
            overlay,
            0.45,
            twin,
            0.55,
            0,
            twin
        )

        cv2.putText(
            twin,
            "!! FIRE DETECTED — EVACUATE IMMEDIATELY !!",
            (20, 28),
            FONT_BOLD,
            0.7,
            (255, 255, 255),
            2
        )

    # ──────────────────────────────────────
    # Legend
    # ──────────────────────────────────────
    legend_y = h - 22

    cv2.rectangle(
        twin,
        (0, legend_y - 4),
        (w, h),
        (18, 18, 26),
        -1
    )

    lx = 10

    for key, info in ZONES.items():

        cv2.circle(
            twin,
            (lx + 6, legend_y + 8),
            5,
            info["glow"],
            -1
        )

        cv2.putText(
            twin,
            info["label"],
            (lx + 16, legend_y + 13),
            FONT,
            0.36,
            (200, 200, 200),
            1
        )

        lx += 120

    return twin