
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
import pytesseract

from analyzer import empty_ah, empty_history, empty_ou, empty_one_x_two


ODDS_RE = re.compile(r"(?<!\d)(1\.\d{2}|[2-9]\.\d{2}|1\d\.\d{2})(?!\d)")
LINE_RE = re.compile(r"(?:^|\s)([+-]?\d+(?:\.\d+)?)(?:\s|$)")
TIME_RE = re.compile(r"(?:Jul\.?\s*\d+\s*)?\d{2}:\d{2}", re.I)


def load_image(path: str) -> np.ndarray:
    image = cv2.imread(path)
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {path}")
    return image


def preprocess(image: np.ndarray, scale: float = 2.2) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(
        gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC
    )
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 31, 9
    )


def crop_ratio(image: np.ndarray, x: float, y: float, w: float, h: float):
    height, width = image.shape[:2]
    x1, y1 = int(width * x), int(height * y)
    x2, y2 = int(width * (x + w)), int(height * (y + h))
    return image[y1:y2, x1:x2]


def ocr(image: np.ndarray, psm: int = 6) -> str:
    ready = preprocess(image)
    return pytesseract.image_to_string(
        ready,
        config=f"--oem 3 --psm {psm}",
        lang="eng",
    )


def odds(text: str) -> list[float]:
    return [float(x) for x in ODDS_RE.findall(text)]


def classify(text: str) -> str:
    low = text.lower()
    if "handicap" in low:
        return "AH"
    if "total" in low and ("over" in low or "under" in low):
        return "O/U"
    if TIME_RE.search(text):
        return "History"
    return "1X2"


def parse_one_x_two(text: str) -> dict[str, list[float]]:
    result: dict[str, list[float]] = {}
    for line in text.splitlines():
        values = odds(line)
        if len(values) < 3:
            continue
        low = line.lower()
        if "pinnacle" in low:
            result["Pinnacle"] = values[-3:]
        elif "average" in low:
            result["Average"] = values[-3:]
        elif "highest" in low:
            result["Highest"] = values[-3:]
    return result


def parse_market_rows(text: str) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for raw in text.splitlines():
        values = odds(raw)
        match = LINE_RE.search(raw.strip())
        if not match or len(values) < 2:
            continue
        line = float(match.group(1))
        rows.append({"line": line, "a": values[-2], "b": values[-1]})
    unique: dict[str, dict[str, float]] = {}
    for row in rows:
        unique[f"{row['line']}|{row['a']}|{row['b']}"] = row
    return list(unique.values())


def parse_history(text: str, side: str = "홈") -> list[list[Any]]:
    rows = []
    for raw in text.splitlines():
        time = TIME_RE.search(raw)
        values = odds(raw)
        if time and values:
            rows.append([time.group(0), side, values[0], values[1] if len(values) > 1 else None])
    return rows


def extract_session(paths: list[str]):
    one = empty_one_x_two()
    ah_rows: list[list[Any]] = []
    ou_rows: list[list[Any]] = []
    history_rows: list[list[Any]] = []
    gallery: list[tuple[str, str]] = []

    one_data: dict[str, list[float]] = {}

    for path in paths[:10]:
        image = load_image(path)
        main = crop_ratio(image, 0.02, 0.10, 0.96, 0.82)
        center = crop_ratio(image, 0.18, 0.35, 0.68, 0.40)

        main_text = ocr(main, 6)
        kind = classify(main_text)

        if kind == "1X2":
            one_data.update(parse_one_x_two(main_text))
        elif kind == "AH":
            for row in parse_market_rows(main_text):
                ah_rows.append([
                    row["line"], row["a"], row["b"],
                    None, None, row["a"], row["b"], None
                ])
        elif kind == "O/U":
            for row in parse_market_rows(main_text):
                ou_rows.append([
                    row["line"], row["a"], row["b"],
                    None, None, row["a"], row["b"]
                ])
        else:
            history_rows.extend(parse_history(ocr(center, 6)))

        gallery.append((path, kind))

    for index, label in enumerate(one["구분"].tolist()):
        values = one_data.get(label)
        if values and len(values) >= 3:
            one.iloc[index, 1:4] = values[:3]

    ah = (
        pd.DataFrame(ah_rows, columns=empty_ah().columns)
        if ah_rows else empty_ah()
    )
    ou = (
        pd.DataFrame(ou_rows, columns=empty_ou().columns)
        if ou_rows else empty_ou()
    )
    history = (
        pd.DataFrame(history_rows, columns=empty_history().columns)
        if history_rows else empty_history()
    )

    return {
        "gallery": gallery,
        "one_x_two": one,
        "ah": ah,
        "ou": ou,
        "history": history,
        "counts": {
            "one_x_two": sum(x is not None for x in one_data.values()),
            "ah": len(ah_rows),
            "ou": len(ou_rows),
            "history": len(history_rows),
        },
    }
