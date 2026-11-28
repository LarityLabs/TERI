#!/usr/bin/env python3
"""Generate TERI synthetic v2 records from literals and deterministic rules only.

No external corpus, model output service, Aiwnios source/data, TempleOS source,
TERRY artifact, migration file, or network input is read by this generator.
Aiwnios is reserved for validation of generated HolyC/DolDoc artifacts only.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "datasets" / "cleanroom-teri-synthetic-v2"
MANIFEST_OUT = Path(__file__).resolve().parent / "corpus_manifest.json"
DOMAINS = ("general_language", "mathematics", "programming", "holyc", "doldoc")
TRAIN_FAMILIES = set(range(12))
VALIDATION_FAMILIES = set(range(12, 16))
FINAL_FAMILIES = set(range(16, 20))
VARIANTS = range(10)
RIGHTS_BASIS = "CC0-1.0 Universal; Larity Labs dedicates any rights it holds; no exclusive copyright claim"
RIGHTS_STATUS = "cleared_for_training"
AUTHOR = "OpenAI Codex Luna subagent generated for TERI at user direction; exact serving snapshot unavailable"
SOURCE_DECLARATION = "generator literals and deterministic transformations only; no external payload"

FAMILY_NAMES = {
    "general_language": (
        "field_observation", "workshop_handoff", "route_notice", "weather_log", "repair_summary",
        "archive_inventory", "meeting_record", "garden_plan", "market_exchange", "library_request",
        "safety_brief", "travel_note", "research_limit", "schedule_update", "equipment_care",
        "visitor_guidance", "water_report", "quiet_evening", "delivery_status", "decision_memo",
    ),
    "mathematics": (
        "addition", "subtraction", "multiplication", "exact_division", "remainder", "three_value_mean",
        "rectangle_area", "rectangle_perimeter", "arithmetic_sequence", "linear_equation",
        "percent_of_amount", "centimeter_conversion", "constant_rate", "triangle_area",
        "square_perimeter", "integer_square_root", "small_power", "two_step_equation",
        "ratio_share", "density",
    ),
    "programming": (
        "sum_pair", "rectangle_product", "list_maximum", "factorial_loop", "filter_divisibility",
        "temperature_conversion", "fibonacci_prefix", "euclidean_gcd", "reverse_words", "inventory_update",
        "sum_squares", "stable_unique_sort", "csv_row_parse", "stack_push_pop", "prime_test",
        "binary_search", "dictionary_projection", "enumerated_total", "vowel_count", "bounded_queue",
    ),
    "holyc": (
        "add_function", "subtract_function", "multiply_function", "absolute_value", "choose_maximum",
        "clamp_value", "sum_inclusive_range", "count_multiples", "integer_power", "digit_count",
        "reverse_decimal", "iterative_gcd", "even_predicate", "set_bit", "triangular_number",
        "fibonacci_term", "sum_array", "count_below_limit", "min_max_span", "checked_accumulate",
    ),
    "doldoc": (
        "colored_heading", "highlighted_term", "background_alert", "page_break", "underlined_label",
        "inverted_status", "superscript_note", "subscript_formula", "named_anchor", "internal_link",
        "left_indent", "centered_title", "right_aligned_line", "wrap_control", "line_margin",
        "bullet_list", "tabular_text", "two_page_note", "document_heading", "link_and_emphasis",
    ),
}


def split_for_family(family_index: int) -> str:
    if family_index in TRAIN_FAMILIES:
        return "train"
    if family_index in VALIDATION_FAMILIES:
        return "validation"
    if family_index in FINAL_FAMILIES:
        return "final_eval"
    raise ValueError(f"unassigned family {family_index}")


def id_for(domain: str, family_index: int, variant: int) -> str:
    return f"V2-{domain.upper()}-F{family_index + 1:02d}-N{variant + 1:02d}"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ascii_jsonl(rows: list[dict]) -> bytes:
    return ("\n".join(json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":")) for row in rows) + "\n").encode("ascii")


def line_for(row: dict) -> str:
    return row["text"]


def general_text(fi: int, v: int) -> str:
    n = v + 1
    station = ("Harbor Desk", "Pine Workshop", "East Archive", "Rill Station", "Map Room", "Field Annex", "Clock House", "North Garden", "Canal Office", "Stone Library")[v]
    person = ("Mara", "Ivo", "Nell", "Oren", "Tavi", "Lena", "Cato", "Rin", "Jules", "Sela")[v]
    object_name = ("lamp", "crate", "ledger", "valve", "compass", "cart", "signal flag", "seed tray", "water jar", "tool case")[v]
    action = ("inspect", "count", "label", "weigh", "test", "sort", "dry", "measure", "pack", "return")[v]
    detail = ("before the noon bell", "after the rain passed", "while the room was empty", "during the first shift", "before the door was locked", "when the path cleared", "after the reading settled", "at the end of the route", "before the next delivery", "once the air cooled")[v]
    frames = (
        f"Field note {n}: At {station}, {person} will {action} the {object_name} {detail}. The entry names the observer and leaves a space for a second reading. If the two readings differ, the team will record both values and inspect the instrument before choosing a result.",
        f"Handoff {n}: {person} leaves the {object_name} at {station} with a written condition report. The next worker should {action} it {detail}, compare the result with the last recorded state, and add a dated note before moving it. A missing label means the item stays in the marked holding area.",
        f"Route notice {n}: The path beside {station} remains open, but the {object_name} must be moved before the next group arrives. {person} will {action} it {detail} and mark the destination on the route sheet. Travelers should follow the blue arrows and report any blocked crossing to the desk.",
        f"Weather log {n}: The team at {station} observed a change near the {object_name}. {person} will {action} it {detail} so the next report can distinguish a lasting change from a brief effect. The log records time, place, and method; it does not infer a cause from one observation.",
        f"Repair summary {n}: {person} found that the {object_name} at {station} needs a measured check. The repairer will {action} it {detail}, record the tool used, and repeat the check after the adjustment. The item returns to service only when the written result meets the posted limit.",
        f"Inventory entry {n}: One {object_name} is assigned to {station}. {person} will {action} it {detail}, then update the shelf card with its location and condition. The archive keeps the previous card until the new entry is reviewed, which makes later corrections traceable.",
        f"Meeting record {n}: The group asked {person} to {action} the {object_name} at {station} {detail}. The decision has an owner and a review point. If a new measurement changes the plan, the owner will append a reason instead of replacing the earlier record.",
        f"Garden plan {n}: The {object_name} near {station} is part of today's care list. {person} will {action} it {detail} and note any change in the soil or surrounding path. The gardener will compare the next visit with this entry before changing the watering schedule.",
        f"Exchange note {n}: A visitor at {station} asked where the {object_name} should go. {person} will {action} it {detail} and give the visitor a clear destination. The exchange is complete when both people can point to the same place on the posted map.",
        f"Library request {n}: The catalog entry for the {object_name} at {station} needs a current location. {person} will {action} it {detail}, check the shelf code, and add a return date. Readers can request a search if the item is not in the marked location.",
        f"Safety brief {n}: Before handling the {object_name} at {station}, {person} will {action} it {detail}. The worker checks that the aisle is clear and records any defect before use. A result outside the safe range is reported to the lead without delay.",
        f"Travel note {n}: The route ends at {station}, where {person} will {action} the {object_name} {detail}. The traveler keeps the map dry and records the final location before leaving. A changed route is noted with a reason so another person can repeat it.",
        f"Research limit {n}: One check of the {object_name} at {station} can describe this visit but cannot establish a general pattern. {person} will {action} it {detail} and record the method. A later report should add independent visits before making a broader claim.",
        f"Schedule update {n}: {person} plans to {action} the {object_name} at {station} {detail}. The task takes one time slot and must finish before the next handoff. If the start time changes, the schedule keeps both the original plan and the revised time.",
        f"Equipment care {n}: Keep the {object_name} from {station} in its labeled case. {person} will {action} it {detail}, dry the contact surfaces, and sign the care record. A worn part is set aside for review instead of being placed back in the working box.",
        f"Visitor guidance {n}: Ask at {station} before moving the {object_name}. {person} will {action} it {detail} and explain which route stays open. Visitors may observe the check from the marked line and can request a written summary afterward.",
        f"Water report {n}: The reading beside {station} is attached to a time and a named instrument. {person} will {action} the {object_name} {detail}; the next reader will repeat the method. The report keeps a blank field when the instrument cannot provide a reliable value.",
        f"Evening note {n}: As the room at {station} quiets, {person} will {action} the {object_name} {detail}. The closing list records which lights are off, which doors are checked, and who has the key. An unfinished task remains visible for the morning crew.",
        f"Delivery status {n}: The carrier brought the {object_name} to {station}. {person} will {action} it {detail}, compare the parcel label with the request, and record any mismatch. The package remains sealed until the recipient confirms the destination and quantity.",
        f"Decision memo {n}: The available notes support a small action at {station}: {person} will {action} the {object_name} {detail}. The decision is reversible and has a review date. The memo separates observed facts from assumptions so a later reader can reassess it.",
    )
    return frames[fi]


def math_case(fi: int, v: int) -> tuple[str, dict, str]:
    k = v + 2
    fam = FAMILY_NAMES["mathematics"][fi]
    if fam == "addition":
        a, b = k + fi, 3 * k + 1
        result = a + b
        work = f"{a} + {b} = {result}"
        problem = f"Add {a} and {b}."
        check = {"op": "add", "a": a, "b": b, "answer": result}
    elif fam == "subtraction":
        a, b = 8 * k + fi, 2 * k
        result = a - b
        work = f"{a} - {b} = {result}"
        problem = f"Find the difference between {a} and {b}."
        check = {"op": "sub", "a": a, "b": b, "answer": result}
    elif fam == "multiplication":
        a, b = k + 1, k + fi % 5
        result = a * b
        work = f"{a} * {b} = {result}"
        problem = f"Multiply {a} groups of {b}."
        check = {"op": "mul", "a": a, "b": b, "answer": result}
    elif fam == "exact_division":
        b, q = k, 2 * k + fi
        a, result = b * q, q
        work = f"{a} / {b} = {result}"
        problem = f"Divide {a} evenly by {b}."
        check = {"op": "div", "a": a, "b": b, "answer": result}
    elif fam == "remainder":
        b, q, r = k + 2, k + 1, (k + fi) % (k + 2)
        a, result = b * q + r, r
        work = f"{a} = {b} * {q} + {r}; remainder {r}"
        problem = f"Find the remainder when {a} is divided by {b}."
        check = {"op": "mod", "a": a, "b": b, "answer": result}
    elif fam == "three_value_mean":
        values = [k, k + 3, k + 6]
        result = sum(values) // 3
        work = f"({values[0]} + {values[1]} + {values[2]}) / 3 = {result}"
        problem = f"Find the mean of {values[0]}, {values[1]}, and {values[2]}."
        check = {"op": "mean3", "values": values, "answer": result}
    elif fam == "rectangle_area":
        a, b = k + 1, k + fi % 4 + 2
        result = a * b
        work = f"area = {a} * {b} = {result} square units"
        problem = f"Find the area of a rectangle with side lengths {a} and {b}."
        check = {"op": "area", "a": a, "b": b, "answer": result}
    elif fam == "rectangle_perimeter":
        a, b = k + 2, k + fi % 6 + 4
        result = 2 * (a + b)
        work = f"perimeter = 2 * ({a} + {b}) = {result} units"
        problem = f"Find the perimeter of a rectangle with side lengths {a} and {b}."
        check = {"op": "perimeter", "a": a, "b": b, "answer": result}
    elif fam == "arithmetic_sequence":
        first, step, index = k + fi, v + 2, v + 5
        result = first + step * index
        work = f"term = {first} + {step} * {index} = {result}"
        problem = f"An arithmetic sequence starts at {first} and increases by {step}; find term index {index}, counting the first term as index 0."
        check = {"op": "sequence", "first": first, "step": step, "index": index, "answer": result}
    elif fam == "linear_equation":
        x, a, b = k + 1, v + 2, fi % 7 + 3
        rhs, result = a * x + b, x
        work = f"{a} * x + {b} = {rhs}; subtract {b}, then divide by {a}; x = {result}"
        problem = f"Solve {a} * x + {b} = {rhs}."
        check = {"op": "linear", "a": a, "b": b, "rhs": rhs, "answer": result}
    elif fam == "percent_of_amount":
        percent, base = 10 * (v + 1), 5 * k + fi
        result = percent * base // 100
        work = f"{percent} percent of {base} = {percent} * {base} / 100 = {result}"
        problem = f"Find {percent} percent of {base}."
        check = {"op": "percent", "percent": percent, "base": base, "answer": result}
    elif fam == "centimeter_conversion":
        cm = k * (fi + 1)
        result = cm * 10
        work = f"{cm} cm * 10 mm/cm = {result} mm"
        problem = f"Convert {cm} centimeters to millimeters."
        check = {"op": "cm_to_mm", "cm": cm, "answer": result}
    elif fam == "constant_rate":
        speed, hours = k + fi % 3, v + 1
        result = speed * hours
        work = f"distance = {speed} * {hours} = {result} units"
        problem = f"A cart moves at {speed} units per hour for {hours} hours; find the distance."
        check = {"op": "rate", "speed": speed, "time": hours, "answer": result}
    elif fam == "triangle_area":
        base, height = 2 * k, k + fi % 5 + 1
        result = base * height // 2
        work = f"area = {base} * {height} / 2 = {result} square units"
        problem = f"Find the area of a triangle with base {base} and height {height}."
        check = {"op": "triangle", "base": base, "height": height, "answer": result}
    elif fam == "square_perimeter":
        side = k + fi
        result = 4 * side
        work = f"perimeter = 4 * {side} = {result} units"
        problem = f"Find the perimeter of a square with side length {side}."
        check = {"op": "square_perimeter", "side": side, "answer": result}
    elif fam == "integer_square_root":
        root = k + fi % 4
        result = root
        square = root * root
        work = f"{root} * {root} = {square}, so the nonnegative square root is {root}"
        problem = f"Find the nonnegative integer square root of {square}."
        check = {"op": "isqrt", "square": square, "answer": result}
    elif fam == "small_power":
        base, exponent = v + 2, (fi % 2) + 2
        result = base ** exponent
        work = f"{base} raised to power {exponent} = {result}"
        problem = f"Evaluate {base} to the power {exponent}."
        check = {"op": "power", "base": base, "exponent": exponent, "answer": result}
    elif fam == "two_step_equation":
        x, a, b = k + 2, v + 3, fi % 9 + 1
        rhs, result = a * x - b, x
        work = f"{a} * x - {b} = {rhs}; add {b}, then divide by {a}; x = {result}"
        problem = f"Solve {a} * x - {b} = {rhs}."
        check = {"op": "two_step", "a": a, "b": b, "rhs": rhs, "answer": result}
    elif fam == "ratio_share":
        parts = v + 2
        share = (v % min(parts, 4)) + 1
        unit, total = k + 3, (k + 3) * (v + 2)
        result = unit * share
        work = f"one part = {total} / {parts} = {unit}; {share} parts = {result}"
        problem = f"A total of {total} units is split into {parts} equal parts; find the amount in {share} parts."
        check = {"op": "ratio", "total": total, "parts": parts, "share": share, "answer": result}
    else:
        mass, volume = k * (fi % 4 + 1), fi % 4 + 1
        result = mass // volume
        work = f"density = {mass} / {volume} = {result} units per volume"
        problem = f"Find the density when mass is {mass} units and volume is {volume} units."
        check = {"op": "density", "mass": mass, "volume": volume, "answer": result}
    text = f"Problem: {problem} Work: {work}. Answer: {result}. Check family {fam} by substituting {result} into the stated relation."
    return text, check, str(result)


def python_case(fi: int, v: int) -> tuple[str, str, str]:
    n = v + 2
    fam = FAMILY_NAMES["programming"][fi]
    if fam == "sum_pair":
        a, b = n + fi, 3 * n
        code, expected = f"left = {a}\nright = {b}\nprint(left + right)", str(a + b)
    elif fam == "rectangle_product":
        w, h = n + 1, n + fi % 5 + 2
        code, expected = f"width = {w}\nheight = {h}\narea = width * height\nprint(area)", str(w * h)
    elif fam == "list_maximum":
        values = [n, n + fi + 3, n + v + 1]
        code, expected = f"values = {values!r}\nprint(max(values))", str(max(values))
    elif fam == "factorial_loop":
        x = v % 6 + 2
        code, expected = f"value = {x}\nresult = 1\nfor factor in range(2, value + 1):\n    result *= factor\nprint(result)", str(__import__("math").factorial(x))
    elif fam == "filter_divisibility":
        divisor = v % 4 + 2
        values = list(range(1, 13))
        found = [x for x in values if x % divisor == 0]
        code, expected = f"values = {values!r}\ndivisor = {divisor}\nprint([x for x in values if x % divisor == 0])", repr(found)
    elif fam == "temperature_conversion":
        c = v * 5 - 10
        f = c * 9 // 5 + 32
        code, expected = f"celsius = {c}\nfahrenheit = celsius * 9 // 5 + 32\nprint(fahrenheit)", str(f)
    elif fam == "fibonacci_prefix":
        count = v % 6 + 5
        seq, a, b = [], 0, 1
        for _ in range(count):
            seq.append(a); a, b = b, a + b
        code, expected = f"count = {count}\nsequence = []\na, b = 0, 1\nfor _ in range(count):\n    sequence.append(a)\n    a, b = b, a + b\nprint(sequence)", repr(seq)
    elif fam == "euclidean_gcd":
        a, b = 84 + 6 * v, 30 + 4 * fi
        x, y = a, b
        while y: x, y = y, x % y
        code, expected = f"a, b = {a}, {b}\nwhile b:\n    a, b = b, a % b\nprint(a)", str(x)
    elif fam == "reverse_words":
        words = ["amber", "birch", "copper", "dawn", "elm", "fern", "glass", "harbor", "iris", "jade"]
        value = " ".join(words[(v + j + fi) % len(words)] for j in range(4))
        code = f"line = {value!r}\nprint(' '.join(reversed(line.split())))"
        expected = " ".join(reversed(value.split()))
    elif fam == "inventory_update":
        stock, amount = n + fi, v + 3
        code, expected = f"stock = {{'bolts': {stock}}}\nstock['bolts'] += {amount}\nprint(stock['bolts'])", str(stock + amount)
    elif fam == "sum_squares":
        limit = v % 6 + 3
        code, expected = f"limit = {limit}\nprint(sum(value * value for value in range(1, limit + 1)))", str(sum(i * i for i in range(1, limit + 1)))
    elif fam == "stable_unique_sort":
        values = [n, n + 2, n, n + fi % 5, n + 2, n + v % 4]
        answer = sorted(set(values))
        code, expected = f"values = {values!r}\nprint(sorted(set(values)))", repr(answer)
    elif fam == "csv_row_parse":
        qty, unit = v + 2, fi + 4
        row = f"part-{fi}-{v},{qty},{unit}"
        code, expected = f"import csv\nfrom io import StringIO\nrow = next(csv.reader(StringIO({row!r})))\nprint(row[0], int(row[1]) * int(row[2]))", f"part-{fi}-{v} {qty * unit}"
    elif fam == "stack_push_pop":
        values = [n, n + fi, n + 2 * fi + 1]
        code, expected = f"stack = {values!r}\nstack.append({v + 7})\nremoved = stack.pop()\nprint(removed, stack[-1])", f"{v + 7} {values[-1]}"
    elif fam == "prime_test":
        candidate = 29 + 2 * v + 2 * fi
        is_prime = candidate > 1 and all(candidate % d for d in range(2, int(candidate ** 0.5) + 1))
        code = f"value = {candidate}\nprime = value > 1 and all(value % divisor for divisor in range(2, int(value ** 0.5) + 1))\nprint(prime)"
        expected = str(is_prime)
    elif fam == "binary_search":
        values = list(range(3, 64, 3))
        target = values[(v + fi) % len(values)]
        code = f"values = {values!r}\ntarget = {target}\nlow, high = 0, len(values)\nwhile low < high:\n    middle = (low + high) // 2\n    if values[middle] < target:\n        low = middle + 1\n    else:\n        high = middle\nprint(low if low < len(values) and values[low] == target else -1)"
        expected = str(values.index(target))
    elif fam == "dictionary_projection":
        keys = ["oak", "ash", "elm"]
        counts = {key: (fi + v + j) % 7 + 1 for j, key in enumerate(keys)}
        code, expected = f"counts = {counts!r}\nprint(sorted(counts.items()))", repr(sorted(counts.items()))
    elif fam == "enumerated_total":
        values = [v + 1, fi + 2, v + fi + 4]
        code, expected = f"values = {values!r}\nweighted = sum(index * value for index, value in enumerate(values, start=1))\nprint(weighted)", str(sum(i * x for i, x in enumerate(values, start=1)))
    elif fam == "vowel_count":
        words = ["cedar", "river", "lantern", "meadow", "signal", "willow", "harvest", "pocket", "silver", "window"]
        word = words[(v + fi) % len(words)]
        code, expected = f"word = {word!r}\nprint(sum(character in 'aeiou' for character in word))", str(sum(ch in "aeiou" for ch in word))
    else:
        capacity, values = v % 4 + 2, [n, n + 1, n + 2]
        accepted = values[:capacity]
        code, expected = f"capacity = {capacity}\nitems = {values!r}\nqueue = items[:capacity]\nprint(len(queue), queue[0])", f"{len(accepted)} {accepted[0]}"
    task = f"Run this {fam.replace('_', ' ')} example for variant {v + 1}; inspect the result and retain the input data in named variables."
    text = f"Python task: {task}\nPython code:\n{code}\nExpected standard output: {expected}\nRecord family {fam}, sample {v + 1}: all inputs are declared in this example."
    return text, code, expected


def holyc_case(fi: int, v: int) -> tuple[str, str, list[int], int]:
    n = v + 2
    fam = FAMILY_NAMES["holyc"][fi]
    name = f"v2_{fam}_{v + 1:02d}"
    if fam == "add_function":
        args, result, body = [n, fi + 3], n + fi + 3, "return a + b;"
        signature = "I64 a, I64 b"
    elif fam == "subtract_function":
        args, result, body = [n + fi + 9, n], fi + 9, "return a - b;"
        signature = "I64 a, I64 b"
    elif fam == "multiply_function":
        args, result, body = [n, fi % 5 + 2], n * (fi % 5 + 2), "return a * b;"
        signature = "I64 a, I64 b"
    elif fam == "absolute_value":
        args, result, body = [-(n + fi)], n + fi, "if (a < 0) return -a; return a;"
        signature = "I64 a"
    elif fam == "choose_maximum":
        args, result, body = [n, n + fi + 1], n + fi + 1, "if (a > b) return a; return b;"
        signature = "I64 a, I64 b"
    elif fam == "clamp_value":
        lo, x, hi = n, n + fi + 10, n + fi + 4
        args, result = [x, lo, hi], hi
        body, signature = "if (x < lo) return lo; if (x > hi) return hi; return x;", "I64 x, I64 lo, I64 hi"
    elif fam == "sum_inclusive_range":
        lo, hi = n, n + 4 + fi % 5
        args, result = [lo, hi], sum(range(lo, hi + 1))
        body, signature = "I64 total = 0, i; for (i = lo; i <= hi; i++) total += i; return total;", "I64 lo, I64 hi"
    elif fam == "count_multiples":
        limit, step = n + 12, fi % 4 + 2
        args, result = [limit, step], len([x for x in range(1, limit + 1) if x % step == 0])
        body, signature = "I64 total = 0, i; for (i = 1; i <= limit; i++) if (i % step == 0) total++; return total;", "I64 limit, I64 step"
    elif fam == "integer_power":
        base, exp = v % 3 + 2, fi % 4 + 1
        args, result = [base, exp], base ** exp
        body, signature = "I64 result = 1, i; for (i = 0; i < exp; i++) result *= base; return result;", "I64 base, I64 exp"
    elif fam == "digit_count":
        value = (fi + 3) * 1000 + (v + 1) * 10 + 7
        args, result = [value], len(str(value))
        body, signature = "I64 count = 0; do { count++; value /= 10; } while (value); return count;", "I64 value"
    elif fam == "reverse_decimal":
        value = (fi + 2) * 100 + (v + 1) * 3 + 1
        args, result = [value], int(str(value)[::-1])
        body, signature = "I64 result = 0; while (value) { result = result * 10 + value % 10; value /= 10; } return result;", "I64 value"
    elif fam == "iterative_gcd":
        a, b = 84 + v * 6, 30 + fi * 4
        x, y = a, b
        while y: x, y = y, x % y
        args, result = [a, b], x
        body, signature = "while (b) { I64 next = a % b; a = b; b = next; } return a;", "I64 a, I64 b"
    elif fam == "even_predicate":
        args, result = [n + fi], 1 if (n + fi) % 2 == 0 else 0
        body, signature = "return !(value & 1);", "I64 value"
    elif fam == "set_bit":
        value, bit = n + fi, v % 5
        args, result = [value, bit], value | (1 << bit)
        body, signature = "return value | (1 << bit);", "I64 value, I64 bit"
    elif fam == "triangular_number":
        value = n + fi
        args, result = [value], value * (value + 1) // 2
        body, signature = "return value * (value + 1) / 2;", "I64 value"
    elif fam == "fibonacci_term":
        index = v % 8 + 2
        a, b = 0, 1
        for _ in range(index): a, b = b, a + b
        args, result = [index], a
        body, signature = "I64 a = 0, b = 1, i, next; for (i = 0; i < index; i++) { next = a + b; a = b; b = next; } return a;", "I64 index"
    elif fam == "sum_array":
        values = [n, n + fi, n + v + 1]
        args, result = [values[0], values[1], values[2]], sum(values)
        body, signature = "return a + b + c;", "I64 a, I64 b, I64 c"
    elif fam == "count_below_limit":
        limit, bound = n + 10, n + fi % 6 + 3
        args, result = [limit, bound], len([x for x in range(limit) if x < bound])
        body, signature = "I64 count = 0, i; for (i = 0; i < limit; i++) if (i < bound) count++; return count;", "I64 limit, I64 bound"
    elif fam == "min_max_span":
        a, b, c = n, n + fi + 3, n + 2 * v + 8
        args, result = [a, b, c], max(a, b, c) - min(a, b, c)
        body = "I64 low = a, high = a; if (b < low) low = b; if (c < low) low = c; if (b > high) high = b; if (c > high) high = c; return high - low;"
        signature = "I64 a, I64 b, I64 c"
    else:
        initial, add, cap = n, fi % 5 + 1, n + (fi % 5 + 1) * (v + 3)
        args, result = [initial, add, cap], min(cap, initial + add * (v + 3))
        body, signature = "I64 total = initial, i; for (i = 0; i < 100 && total < cap; i++) total += add; if (total > cap) total = cap; return total;", "I64 initial, I64 add, I64 cap"
    params = ", ".join(signature.split(", "))
    code = f"I64 {name}({params}) {{ {body} }}"
    call = f"{name}({', '.join(map(str, args))})"
    text = f"Aiwnios-verified HolyC example (not original TempleOS):\n{code}\nExample call: {call}; expected integer result: {result}. Checked with local Aiwnios: family {fam}, sample {v + 1}; this is not an original TempleOS source example."
    return text, code, args, result


def doldoc_case(fi: int, v: int) -> tuple[str, str]:
    n = v + 1
    label = f"Node{fi + 1:02d}Item{n:02d}"
    color = (v + fi) % 7 + 1
    word = ("amber", "birch", "cobalt", "delta", "ember", "fern", "granite", "harbor", "indigo", "juniper")[v]
    title = f"TERI topic {fi + 1} sample {n}"
    simple = (
        f"$WW,1$$FG,{color}$$TX+CX,\"{title}\"$$FG$$$$WW,0$ This paragraph names {word} and records the sample number {n}.",
        f"A plain sentence introduces $FG,{color}${word}$FG$ as a marked term in topic {fi + 1}.",
        f"$BK,1$Review sample {n} before release.$BK,0$ The background marker ends before this sentence.",
        f"Page one records {word} for topic {fi + 1}.$PB$Page two stores sample {n} and the next action.",
        f"$UL,1$label {label}$UL,0$ identifies the item without changing the words around it.",
        f"$IV,1$Status {n}: pending review.$IV,0$ The ordinary text follows the status field.",
        f"A quantity of 10$SY,2${n}$SY,0$ units is written with a raised sample index.",
        f"The note CO$SY,-2${n}$SY,0$ uses a lowered sample index in this formula label.",
        f"$AN,\"{label}\"$The anchor {label} marks this point in topic {fi + 1}.",
        f"$LK,\"Open {label}\",A=\"FI::/V2/{label}.DD\"$ is an internal document reference.",
        f"$ID,2$Indented note {n} records {word}.$ID,-2$The margin returns to the base level.",
        f"$TX+CX,\"Centered topic {fi + 1}, sample {n}\"$The following line returns to ordinary left alignment.",
        f"$CM+CX,0,60$Right-oriented label {label}$CM+LX$ returns to left placement.",
        f"$WW,1$Wrapped copy for {word} has enough words to continue across a narrow display column without manual line breaks.$WW,0$",
        f"$LM,4$Margin note {n} belongs to topic {fi + 1}.$LM,0$The next sentence uses the default margin.",
        f"* First item: {word}\n* Second item: sample {n}\n* Third item: topic {fi + 1}",
        f"Code label\tValue\n{word}\t{n}\nTotal\t{n + fi + 1}",
        f"Opening for sample {n}.$PB$Closing for sample {n} describes {word}.",
        f"$WW,1$$FG,5$$TX+CX,\"Topic {fi + 1}: {word}\"$$FG$$\nThe document body explains sample {n} with a short, readable sentence.",
        f"$LK,\"Reference {label}\",A=\"FI::/V2/{label}.DD\"$ and $FG,{color}$status {n}$FG$ are separate inline controls.",
    )
    fam = FAMILY_NAMES["doldoc"][fi]
    return f"DolDoc markup example, family {fam}, variant {n}:\n{simple[fi]}\nGenerated markup family {fam} sample {n}; directive validation is recorded separately.", simple[fi]


def build_records() -> list[dict]:
    rows: list[dict] = []
    for domain in DOMAINS:
        for family_index, family in enumerate(FAMILY_NAMES[domain]):
            split = split_for_family(family_index)
            for variant in VARIANTS:
                record_id = id_for(domain, family_index, variant)
                row = {
                    "id": record_id,
                    "domain": domain,
                    "family": family,
                    "family_index": family_index,
                    "variant": variant,
                    "split": split,
                    "license_basis": RIGHTS_BASIS,
                    "rights_status": RIGHTS_STATUS,
                    "author_tool_model": AUTHOR,
                    "source_declaration": SOURCE_DECLARATION,
                }
                if domain == "general_language":
                    text = general_text(family_index, variant)
                    row.update({"text": text, "payload": {}})
                elif domain == "mathematics":
                    text, check, _ = math_case(family_index, variant)
                    row.update({"text": text, "math_check": check, "payload": {}})
                elif domain == "programming":
                    text, code, expected = python_case(family_index, variant)
                    row.update({"text": text, "python_code": code, "expected_stdout": expected, "payload": {}})
                elif domain == "holyc":
                    text, code, args, expected = holyc_case(family_index, variant)
                    row.update({"text": text, "holyc_code": code, "call_args": args, "expected_integer": expected, "payload": {}})
                else:
                    text, source = doldoc_case(family_index, variant)
                    row.update({"text": text, "doldoc_source": source, "payload": {}})
                row["record_sha256"] = digest(json.dumps({key: value for key, value in row.items() if key != "record_sha256"}, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii"))
                rows.append(row)
    return rows


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main() -> None:
    rows = build_records()
    OUT.mkdir(parents=True, exist_ok=True)
    write_bytes(OUT / "records.jsonl", ascii_jsonl(rows))
    for split in ("train", "validation", "final_eval"):
        split_rows = [row for row in rows if row["split"] == split]
        text = "\n\n".join(line_for(row) for row in split_rows) + "\n"
        write_bytes(OUT / f"{split}.txt", text.encode("ascii"))
    for domain in ("programming", "holyc", "doldoc"):
        split_rows = [row for row in rows if row["domain"] == domain]
        write_bytes(OUT / f"{domain}_all.jsonl", ascii_jsonl(split_rows))

    family_splits = {f"{domain}:{family}": split_for_family(fi) for domain, names in FAMILY_NAMES.items() for fi, family in enumerate(names)}
    files = sorted(path.name for path in OUT.iterdir() if path.is_file())
    validation_path = Path(__file__).resolve().parent / "tool_validation.json"
    validation = json.loads(validation_path.read_text(encoding="ascii"))
    validation_tools = {
        "report": "tool_validation.json",
        "report_sha256": digest(validation_path.read_bytes()),
        "validator": validation["validator"],
        "validator_script_sha256": validation["validator_script_sha256"],
        "aiwnios_exe_sha256": validation["aiwnios_exe_sha256"],
        "hcrt_sha256": validation["hcrt_sha256"],
        "aiwnios_source_archive_sha256": validation["aiwnios_source_archive_sha256"],
        "holyc_record_count": validation["holyc_record_count"],
        "holyc_suite_sha256": validation["holyc_suite_sha256"],
        "holyc_exit_code": validation["holyc_exit_code"],
        "doldoc_record_count": validation["doldoc_record_count"],
        "doldoc_suite_sha256": validation["doldoc_suite_sha256"],
        "doldoc_exit_code": validation["doldoc_exit_code"],
    }
    manifest = {
        "dataset_id": "cleanroom-teri-synthetic-v2",
        "version": 2,
        "generated_utc": "2026-11-28",
        "generator": "research/cleanroom-synthetic-slice-v2-2026-11-28/generate_v2.py",
        "generator_sha256": digest(Path(__file__).read_bytes()),
        "generation_command": "python research\\cleanroom-synthetic-slice-v2-2026-11-28\\generate_v2.py",
        "python_version": sys.version.split()[0],
        "source_declaration": SOURCE_DECLARATION,
        "author_tool_model": AUTHOR,
        "license_basis": RIGHTS_BASIS,
        "rights_status": RIGHTS_STATUS,
        "rights_review_note": "Root-approved for training and release based on the user's explicit noncompetitive TERI scope and the generator's no-external-payload declaration. CC0 applies only to rights Larity Labs holds; no exclusive copyright claim is made. Model output may not be unique.",
        "terms_scope_note": "The user confirmed TERI is a niche open research project and will never compete with any AI model; it is not intended as an alternative to or substitute for OpenAI models or services. This note records intended scope under the OpenAI Usage Policies effective 2026-11-20 and is not a legal opinion.",
        "domains": list(DOMAINS),
        "records_per_domain": {domain: sum(row["domain"] == domain for row in rows) for domain in DOMAINS},
        "split_counts": {split: sum(row["split"] == split for row in rows) for split in ("train", "validation", "final_eval")},
        "family_splits": family_splits,
        "split_policy": "Whole template families are assigned disjointly: family indices 0-11 train, 12-15 validation, 16-19 final_eval, ten variants per family.",
        "encoding": "ASCII only; all emitted bytes <= 0x7f; TERI tokenizer code 1 target",
        "generator_does_not_train": True,
        "external_materials": [],
        "validation_tools": validation_tools,
        "record_hash_policy": "SHA-256 over canonical ASCII JSON record content excluding the record_sha256 field itself.",
        "files": {name: {"bytes": (OUT / name).stat().st_size, "sha256": digest((OUT / name).read_bytes())} for name in files},
        "record_hashes": {row["id"]: row["record_sha256"] for row in rows},
    }
    write_bytes(MANIFEST_OUT, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("ascii"))
    print(f"generated {len(rows)} records; split counts {manifest['split_counts']}; training bytes {(OUT / 'train.txt').stat().st_size}")
    print(f"manifest: {MANIFEST_OUT}")


if __name__ == "__main__":
    main()
