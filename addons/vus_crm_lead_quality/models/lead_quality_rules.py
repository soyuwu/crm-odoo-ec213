"""Pure, deliberately conservative matching and business priority rules."""

import re

# Exact aliases only; trim/casefold is applied to incoming names.
COURSE_POINTS = {
    "ielts 6.0 intensive": 55,
    "ielts": 40,
    "ielts foundation": 40,
    "ielts preparation": 40,
    "toeic": 25,
    "english communication": 25,
    "other course": 15,
    "khóa học khác": 15,
    "kids": 15,
    "teens": 15,
}
# Production aliases confirmed by the owner: Website is exclusively WordPress,
# and Walk-in is manual entry. Other existing UTM sources remain unmapped.
SOURCE_POINTS = {
    "wordpress": 45,
    "website": 45,
    "manual": 30,
    "nhập tay": 30,
    "walk-in": 30,
}


def normalize_email(value):
    """Accept one bare address; do not rewrite dots, plus tags or domains."""
    value = (value or "").strip().casefold()
    if len(value) > 254 or value.count("@") != 1:
        return False
    local, domain = value.split("@")
    if (not local or len(local) > 64 or local.startswith(".")
            or local.endswith(".") or ".." in local
            or not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+", local)):
        return False
    labels = domain.split(".")
    if len(labels) < 2 or any(
        not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in labels
    ):
        return False
    return value


def normalize_phone(value):
    """VN mobiles, or explicit international + numbers (8–15 digits).

    International validation is structural, not a country numbering database.
    VN landlines, extensions and unqualified foreign numbers are unsupported.
    """
    value = (value or "").strip()
    if not value or not re.fullmatch(r"[+0-9\s().-]+", value):
        return False
    number = re.sub(r"[\s().-]", "", value)
    if re.fullmatch(r"0[35789][0-9]{8}", number):
        return "+84" + number[1:]
    if re.fullmatch(r"\+?84[35789][0-9]{8}", number):
        return "+" + number.lstrip("+")
    if number.startswith("+84"):
        return False
    if re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
        return number
    return False


def priority_tier(score):
    return "hot" if score >= 80 else "warm" if score >= 50 else "cold"


def score_lead(tag_names, source_name):
    """Return components and a stable explanation without contact information."""
    matches = sorted(
        (COURSE_POINTS[name.strip().casefold()], name.strip().casefold())
        for name in tag_names if name and name.strip().casefold() in COURSE_POINTS
    )
    course_points, course = matches[-1] if matches else (0, "missing/unmapped course")
    source = (source_name or "").strip().casefold()
    source_points = SOURCE_POINTS.get(source, 0)
    source = source if source in SOURCE_POINTS else "missing/unmapped source"
    score = min(100, max(0, course_points + source_points))
    explanation = (
        f"Course: {course} ({course_points}); source: {source} ({source_points}). "
        f"Highest mapped course only. Total: {score}/100."
    )
    return course_points, source_points, score, priority_tier(score), explanation
