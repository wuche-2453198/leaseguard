"""Local bounded second pass on currency-labelled, underlined form fields.

Coordinates come only from the uploaded page. No expected value, case state, or
external service is available here. Readings are proposals, never page text.
"""

import re
from collections import Counter
from decimal import Decimal

import cv2
import numpy as np

LABEL = re.compile(
    r"(?P<deposit>押金|保证金)|(?P<monthly_rent>租金每月|月租金?|每月租金)"
)
DIGITS = re.compile(r"[:：￥¥\s]*([0-9]{1,9}(?:\.[0-9]{1,2})?)[元\s]*")


def consensus(readings):
    votes = Counter()
    for text, score in readings:
        match = DIGITS.fullmatch(text.strip())
        if match and score >= 0.50:
            fen = int(Decimal(match[1]) * 100)
            if fen > 0:
                votes[fen] += 1
    if not votes:
        return None, 0, []
    value, count = votes.most_common(1)[0]
    return (
        (value if count >= 3 and count * 2 > len(readings) else None),
        count,
        [{"fen": v, "votes": n} for v, n in votes.most_common()],
    )


def _boxes(image, engine):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    x0, y0, w, h = cv2.boundingRect(cv2.inRange(gray, 0, 210))
    if w < 250 or h < 80:
        return
    rows, _ = engine(image[y0 : y0 + h, x0 : x0 + w])
    for box, text, _ in rows or []:
        label = LABEL.search(text)
        if not label:
            continue
        currency = re.search(r"人民币[￥¥]?|[￥¥]", text[label.end() :])
        if not currency or currency.start() > 5:
            continue
        left, top = np.min(box, axis=0)
        right, bottom = np.max(box, axis=0)
        line = int(bottom - top)
        if line < 12:
            continue
        # Estimate where the label ends, then snap to the nearest long rule
        # on its baseline. Avoid dates above and payment intervals to the right.
        anchor = x0 + left + (right - left) * (label.end() + currency.end()) / len(text)
        base = y0 + bottom
        x = max(0, int(anchor - 2 * line))
        y = max(0, int(base - 0.65 * line))
        band = gray[y : int(base + 0.15 * line), x : int(anchor + 11 * line)]
        if not band.size:
            continue
        ink = cv2.adaptiveThreshold(
            band, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 16
        )
        rules = cv2.morphologyEx(
            cv2.dilate(ink, np.ones((3, 3), np.uint8)),
            cv2.MORPH_OPEN,
            np.ones((1, int(1.8 * line)), np.uint8),
        )
        options = [
            (abs(x + a - anchor), int(x + a), int(y + b), int(width))
            for a, b, width, height, _ in cv2.connectedComponentsWithStats(rules)[2][1:]
            if abs(x + a - anchor) < 1.5 * line and height < 0.35 * line
        ]
        if options:
            _, start, baseline, width = min(options)
            yield label.lastgroup, start, baseline, width, line


def proposals(data, engine):
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape[0] * image.shape[1] > 24_000_000:
        return []
    hints = []
    for key, start, base, width, line in _boxes(image, engine):
        if len(hints) >= 4:
            break
        windows = []
        for margin, height in (
            (0.55, 1.20),
            (0.35, 1.35),
            (0.45, 1.25),
            (0.2, 1.15),
            (0.6, 1.30),
        ):
            left = max(0, int(start - margin * line))
            right = min(image.shape[1], int(start + width + 0.12 * line))
            top = max(0, int(base - height * line))
            windows.append(image[top : base + int(0.2 * line), left:right])
        readings, _ = engine.text_rec(windows)
        fen, agree, variants = consensus(readings)
        bounds = [
            max(0, start - 4 * line),
            max(0, base - 2 * line),
            min(image.shape[1], start + width + 2 * line),
            min(image.shape[0], base + line // 2),
        ]
        hints.append(
            {
                "field": key,
                "candidate_fen": fen,
                "votes": agree,
                "attempts": len(windows),
                "variants": variants,
                "box": bounds,
            }
        )
    return hints


def preview(data: bytes, box: list[int]) -> bytes:
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    x, y, right, bottom = box
    return cv2.imencode(".png", image[y:bottom, x:right])[1].tobytes()
