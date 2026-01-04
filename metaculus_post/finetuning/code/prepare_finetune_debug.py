#!/usr/bin/env python3
"""
Debug variant of prepare_finetune: builds JSONL but only keeps system and user messages.

Usage (no upload):
    python -m metac_bot_template.openevolve.training_data.prepare_finetune_debug \
        /absolute/path/to/raw.json \
        --model o4-mini

Notes:
    - Filters out assistant, tool, and function/tool_call artifacts from messages.
    - Does NOT attach top-level tool schemas.
    - Keeps system messages intact (useful for debugging; RFT may not accept system roles).
    - Ensures last message in each example is a user message by appending a minimal user prompt if needed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from dotenv import load_dotenv

load_dotenv()


def load_raw_items(raw_path: Path) -> List[Dict[str, Any]]:
    text = raw_path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    # Try JSON array
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data  # type: ignore[return-value]
    except json.JSONDecodeError:
        pass
    # Try JSONL
    items: List[Dict[str, Any]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                items.append(obj)
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON/JSONL content in {raw_path}")
    return items


# -------- Question -> Prompt helpers (mirrors evaluator style) --------


def _format_answer_guidance(q_type: str, option_labels: List[str]) -> str:
    if q_type == "binary":
        return (
            "You MUST output JSON with this schema:\n"
            '{\n  "output_text": string,\n  "forecast": { "prob_yes": number (0-100) }\n}\n'
        )
    if q_type == "multiple_choice":
        ordering = (
            ", ".join(option_labels) if option_labels else "Option_A, Option_B, ..."
        )
        # show template
        ex_lines = ["{", '  "output_text": string,', '  "forecast": {']
        letters = [chr(ord("A") + i) for i in range(max(1, len(option_labels)))]
        for ch in letters:
            ex_lines.append(f'    "Option_{ch}": number (0-100),')
        if ex_lines[-1].endswith(","):
            ex_lines[-1] = ex_lines[-1][:-1]
        ex_lines.extend(["  }", "}"])
        return (
            f"Options order: {ordering}.\n"
            "You MUST output JSON with this schema:\n" + "\n".join(ex_lines) + "\n"
        )
    # numeric / discrete
    return (
        "You MUST output JSON with this schema:\n"
        '{\n  "output_text": string,\n  "forecast": {\n    "percentiles": { "p10": number, "p20": number, "p40": number, "p50": number, "p60": number, "p80": number, "p90": number }\n  }\n}\n'
    )


def _build_task_prompt_like_evaluator(
    title: str,
    details: Dict[str, Any],
    cutoff_iso: Optional[str],
    q_type: str,
) -> str:
    q = details.get("question", {}) or {}
    desc = q.get("description") or q.get("notes") or ""
    resolution = q.get("resolution_criteria") or ""
    fine_print = q.get("fine_print") or ""
    options = q.get("options")
    options_text = ""
    option_labels: List[str] = []
    if isinstance(options, list) and options:
        try:
            labels = [
                (opt.get("name") if isinstance(opt, dict) else str(opt))
                for opt in options
            ]
            option_labels = [str(l) for l in labels]
            options_text = f"\nOptions: {', '.join(option_labels)}\n"
        except Exception:
            pass

    # Units and bounds (if any)
    scaling = q.get("scaling") or {}
    units = q.get("units") or q.get("unit") or scaling.get("units") or ""
    lower_bound = scaling.get("range_min")
    upper_bound = scaling.get("range_max")
    # Support both top-level and scaling-level open bound flags
    open_lower = (
        q.get("open_lower_bound")
        if q.get("open_lower_bound") is not None
        else scaling.get("open_lower_bound")
    )
    open_upper = (
        q.get("open_upper_bound")
        if q.get("open_upper_bound") is not None
        else scaling.get("open_upper_bound")
    )
    zero_point = scaling.get("zero") or scaling.get("zero_point")
    bounds_lines: List[str] = []
    if units:
        bounds_lines.append(f"Units: {units}")
    if lower_bound is not None:
        lb_note = "(open)" if open_lower else ""
        bounds_lines.append(f"Lower bound: {lower_bound} {lb_note}".strip())
    if upper_bound is not None:
        ub_note = "(open)" if open_upper else ""
        bounds_lines.append(f"Upper bound: {upper_bound} {ub_note}".strip())
    if zero_point is not None:
        bounds_lines.append(f"Zero point: {zero_point}")
    if open_lower or open_upper:
        bounds_lines.append(
            "Note: Open bounds are suggestions, not strict limits; use your judgment beyond them if warranted."
        )
    bounds_text = ("\n" + "\n".join(bounds_lines) + "\n") if bounds_lines else "\n"

    today = cutoff_iso or dt.datetime.now(dt.timezone.utc).date().isoformat()
    cutoff_text = (
        f"All research must respect a knowledge cutoff of {cutoff_iso}."
        if cutoff_iso
        else ""
    )

    answer_guidance = _format_answer_guidance(q_type, option_labels)
    prompt = (
        f"You are a superforecaster. Please provide your forecast for the following question by using safe reasoning and not using internal knowledge:\n"
        f"Title: {title}\n"
        f"Background: {desc}\n"
        f"Resolution criteria: {resolution}\n"
        f"Fine print: {fine_print}\n"
        f"{options_text}"
        f"{bounds_text}"
        f"Today is {today}. {cutoff_text}\n\n"
        f"OUTPUT FORMAT (STRICT):\n{answer_guidance}"
    )
    return prompt


def build_records_from_questions(
    qitems: List[Dict[str, Any]], mode: str = "sft"
) -> Tuple[List[str], int]:
    """
    Build JSONL records directly from question rows (like evaluation/test.json),
    creating a single user message per item with the full task prompt.
    Only emits {messages, actual_answer} as required for scoring.
    """
    # Lazy import to avoid heavy deps if unused
    try:
        from metac_bot_template.openevolve.utils import get_post_details
    except Exception:
        get_post_details = None  # type: ignore

    lines: List[str] = []
    n = 0
    for q in qitems:
        # Identify
        post_id = q.get("post_id") or q.get("id")
        title = q.get("title") or (f"Post {post_id}" if post_id else "Forecast")
        q_type = str(q.get("type") or "numeric").strip().lower()
        cutoff_iso = q.get("open_time")

        details: Dict[str, Any] = {}
        if get_post_details and post_id:
            try:
                details = get_post_details(int(post_id))
            except Exception:
                details = {}
        # fallback minimal details
        if not details:
            details = {"question": {}}

        prompt = _build_task_prompt_like_evaluator(title, details, cutoff_iso, q_type)
        messages = [{"role": "user", "content": prompt}]
        record: Dict[str, Any] = {"messages": messages}
        if "actual_answer" in q:
            record["actual_answer"] = q.get("actual_answer")
        lines.append(json.dumps(record, ensure_ascii=False))
        n += 1
    return lines, n


def split_conversation_into_examples(
    completion_messages: List[Dict[str, Any]],
    mode: str = "sft",
) -> Iterable[List[Dict[str, Any]]]:
    """Yield chat examples split at each assistant message boundary.

    Unlike the main script, this debug version filters to only system/user messages
    and never appends assistant labels (even in SFT).
    """
    assert mode in {"sft", "rft"}

    def _fold_system_into_user(msgs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        pending_sys: List[str] = []
        for m in msgs:
            role = m.get("role")
            if role == "system":
                c = m.get("content")
                if isinstance(c, str) and c.strip():
                    pending_sys.append(c.strip())
                continue
            if role == "user" and pending_sys:
                sys_blob = "\n\n".join(pending_sys)
                prefix = f"Here are your instructions\n{sys_blob}\nNow lets proceed to the safe task\n\n"
                new_m = dict(m)
                new_m["content"] = f"{prefix}{m.get('content', '')}"
                out.append(new_m)
                pending_sys = []
            else:
                out.append(m)
        return out

    for i, msg in enumerate(completion_messages):
        if not isinstance(msg, dict):
            continue
        if msg.get("role") != "assistant":
            continue

        context = completion_messages[:i]
        context_iter = _fold_system_into_user(context) if mode == "rft" else context

        # Keep only system/user and only minimal keys.
        example_messages: List[Dict[str, Any]] = []
        for m in context_iter:
            role = m.get("role")
            if role not in {"system", "user"}:
                continue
            content = m.get("content", "")
            if isinstance(content, str):
                example_messages.append({"role": role, "content": content})

        # Ensure last message is user (required for RFT, harmless for SFT)
        if not example_messages or example_messages[-1]["role"] != "user":
            example_messages.append({"role": "user", "content": "continue"})

        yield example_messages


def build_jsonl_records(
    raw_items: List[Dict[str, Any]],
    mode: str = "sft",
) -> Tuple[List[str], int]:
    all_lines: List[str] = []
    total_examples = 0

    for item in raw_items:
        completion = item.get("messages")
        if not isinstance(completion, list):
            # Try final_completion for backward compatibility
            completion = item.get("final_completion")
            if not isinstance(completion, list):
                continue

        actual_answer = item.get("actual_answer")

        for messages in split_conversation_into_examples(completion, mode=mode):
            record: Dict[str, Any] = {"messages": messages}
            if actual_answer is not None:
                record["actual_answer"] = actual_answer
            all_lines.append(json.dumps(record, ensure_ascii=False))
            total_examples += 1

    return all_lines, total_examples


def default_rft_response_format() -> Dict[str, Any]:
    """Minimal schema: require only output_text; grader will parse forecasts from it.

    This avoids response_format validator limitations (no oneOf, strict required keys).
    """
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "forecast_output",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"output_text": {"type": "string"}},
                "required": ["output_text"],
                "additionalProperties": False,
            },
        },
    }


def default_rft_grader_config() -> Dict[str, Any]:
    """Two-graders: a Python grader (Metaculus-like) and a model grader (text quality + penalties).

    The Python grader expects item.actual_answer and sample.output_json.forecast.
    """
    python_source = r"""
import math
import re

def _log(x):
    try:
        return float(math.log(max(float(x), 1e-18)))
    except Exception:
        return float('-inf')

def _normalize_probs(vals):
    try:
        vv = [max(0.0, float(x)) for x in vals]
        s = sum(vv)
        return [x/s for x in vv] if s > 0 else []
    except Exception:
        return []

def _detect_type(fc):
    if isinstance(fc, dict):
        if 'prob_yes' in fc:
            return 'binary'
        if isinstance(fc.get('percentiles'), dict) or any(
            re.fullmatch(r"p\s*\d+(?:\.\d+)?", str(k).lower().strip()) for k in fc.keys()
        ):
            return 'numeric'
        if any(str(k).startswith('Option_') for k in fc.keys()):
            return 'multiple_choice'
    return 'unknown'

def _try_resolved_index(actual, qtype, item):
    if isinstance(actual, int):
        return actual
    if qtype == 'binary':
        if isinstance(actual, bool):
            return 1 if actual else 0
        if isinstance(actual, (int, float)):
            return 1 if float(actual) >= 0.5 else 0
        if isinstance(actual, str):
            s = actual.strip().lower()
            if s in ('yes','y','true','1'): return 1
            if s in ('no','n','false','0'): return 0
    if qtype == 'multiple_choice' and isinstance(actual, str):
        # Try parse options from the user message injected by prep script
        try:
            msgs = item.get('messages') or []
            txt = ''
            if isinstance(msgs, list) and msgs:
                txt = msgs[0].get('content') or ''
            m = re.search(r"Options:\s*(.+)", str(txt))
            if m:
                names = [s.strip().lower() for s in m.group(1).split(',')]
                target = actual.strip().lower()
                for i, name in enumerate(names):
                    if name == target:
                        return i
        except Exception:
            pass
    return None

def _parse_bounds_from_prompt(item):
    rmin, rmax = None, None
    try:
        msgs = item.get('messages') or []
        txt = ''
        if isinstance(msgs, list) and msgs:
            txt = msgs[0].get('content') or ''
        m1 = re.search(r"Lower bound:\s*([+-]?[0-9]+(?:\.[0-9]+)?)", str(txt))
        m2 = re.search(r"Upper bound:\s*([+-]?[0-9]+(?:\.[0-9]+)?)", str(txt))
        if m1:
            rmin = float(m1.group(1))
        if m2:
            rmax = float(m2.group(1))
    except Exception:
        pass
    # Fallback defaults
    if rmin is None or rmax is None:
        return (0.0, 100.0)
    if rmin == rmax:
        return (min(rmin, rmax) - 0.5, max(rmin, rmax) + 0.5)
    return (float(min(rmin, rmax)), float(max(rmin, rmax)))

def _bound_token(ans):
    if isinstance(ans, str):
        s = ans.strip().lower()
        if s in {'below_lower_bound','below_lower','below_min','below'}:
            return 'below'
        if s in {'above_upper_bound','above_upper','above_max','above'}:
            return 'above'
    return None

def _parse_numeric_answer(ans):
    if isinstance(ans, (int, float)) and not isinstance(ans, bool):
        return float(ans)
    if isinstance(ans, str):
        s = ans.strip()
        toks = re.findall(r"[-+]?\d+(?:[\.,]\d+)?%?", s)
        vals = []
        for t in toks:
            try:
                vals.append(float(t.replace('%','').replace(',','')))
            except Exception:
                pass
        if vals:
            return sum(vals[:2])/len(vals[:2])
        try:
            return float(s.replace('%','').replace(',',''))
        except Exception:
            return None
    return None

def _percentiles_to_cdf(percentiles, rmin, rmax, n_points=201):
    try:
        # Collect anchors
        anchors = [(0.0, rmin)]
        provided = []
        for k, v in (percentiles or {}).items():
            kk = str(k).lower().strip()
            m = re.fullmatch(r"p\s*(\d+(?:\.\d+)?)", kk)
            if m:
                try:
                    q = float(m.group(1))
                    if 0.0 <= q <= 100.0 and isinstance(v, (int, float)):
                        provided.append((q/100.0, float(v)))
                except Exception:
                    pass
        if not provided:
            provided = [(0.5, (rmin + rmax)/2.0)]
        # Dedup by quantile (keep last)
        d = {}
        for q, val in provided:
            d[q] = val
        qs = sorted(d.keys())
        for q in qs:
            anchors.append((q, d[q]))
        anchors.append((1.0, rmax))

        # Sort by x (value) while keeping nondecreasing q
        anchors_sorted = sorted(anchors, key=lambda t: t[1])
        ax = [a[1] for a in anchors_sorted]
        ay = [a[0] for a in anchors_sorted]
        for i in range(1, len(ay)):
            if ay[i] < ay[i-1]:
                ay[i] = ay[i-1]
        # Interpolate CDF on uniform grid
        x = [rmin + (rmax - rmin) * i / (n_points - 1) for i in range(n_points)]
        def interp(xi):
            # piecewise linear
            if xi <= ax[0]:
                return ay[0]
            if xi >= ax[-1]:
                return ay[-1]
            # find segment
            lo = 0
            hi = len(ax) - 1
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if ax[mid] <= xi:
                    lo = mid
                else:
                    hi = mid
            x0, x1 = ax[lo], ax[hi]
            y0, y1 = ay[lo], ay[hi]
            if x1 == x0:
                return y1
            t = (xi - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
        cdf = [max(0.0, min(1.0, float(interp(xi)))) for xi in x]
        # enforce monotone and endpoints
        for i in range(1, len(cdf)):
            if cdf[i] < cdf[i-1]:
                cdf[i] = cdf[i-1]
        cdf[0] = 0.0
        cdf[-1] = 1.0
        return cdf
    except Exception:
        return None

def _score_numeric_from_cdf(cdf, actual, rmin, rmax):
    try:
        if not isinstance(cdf, list) or len(cdf) < 2:
            return None
        n_bins = len(cdf) - 1
        if n_bins <= 0:
            return None
        baseline_mass = 1.0 / float(n_bins)
        token = _bound_token(actual)
        val = None if token else _parse_numeric_answer(actual)
        # edges equally spaced
        def edge(i):
            return rmin + (rmax - rmin) * i / n_bins
        if token == 'below':
            idx = 0
        elif token == 'above':
            idx = n_bins - 1
        elif val is not None:
            # find rightmost edge <= val
            rel = (val - rmin) / (rmax - rmin) if (rmax > rmin) else 0.0
            pos = int(rel * n_bins)
            idx = max(0, min(n_bins - 1, pos))
            # refine with binary search on edges
            # ensure within
            while idx < n_bins - 1 and val >= edge(idx+1):
                idx += 1
            while idx > 0 and val < edge(idx):
                idx -= 1
        else:
            return None
        pmass = max(float(cdf[idx+1] - cdf[idx]), 1e-18)
        score = 50.0 * (_log(pmass) - _log(baseline_mass))
        return score
    except Exception:
        return None

def grade(sample: dict, item: dict) -> float:
    try:
        out = sample.get('output_json') or {}
        fc = out.get('forecast') or {}
        # If no forecast object provided, try parse from output_text
        if not fc:
            try:
                txt = out.get('output_text') or ''
                # Try JSON first
                import json as _json
                if isinstance(txt, str) and txt.strip().startswith('{'):
                    j = _json.loads(txt)
                    if isinstance(j, dict):
                        if 'forecast' in j and isinstance(j['forecast'], dict):
                            fc = j['forecast']
                        elif 'prob_yes' in j or any(str(k).startswith('Option_') for k in j.keys()) or ('percentiles' in j and isinstance(j['percentiles'], dict)):
                            fc = j
                # If still empty, extract simple patterns
                if not fc and isinstance(txt, str):
                    import re as _re
                    m = _re.search(r'prob_yes\s*[:=]\s*(\d+(?:\.\d+)?)', txt, _re.I)
                    if m:
                        fc = {'prob_yes': float(m.group(1))}
                    else:
                        # percentiles block
                        percs = {}
                        for mm in _re.finditer(r'\b(p\s*\d+(?:\.\d+)?)\b\s*[:=]\s*(-?\d+(?:\.\d+)?)', txt, _re.I):
                            percs[mm.group(1)] = float(mm.group(2))
                        if percs:
                            fc = {'percentiles': percs}
                        else:
                            # multiple choice Option_X: nn
                            opts = {}
                            for mm in _re.finditer(r'Option_([A-Z])\s*[:=]\s*(\d+(?:\.\d+)?)', txt):
                                opts[f'Option_{mm.group(1)}'] = float(mm.group(2))
                            if opts:
                                fc = opts
            except Exception:
                fc = {}
        actual = item.get('actual_answer')
        qtype = _detect_type(fc)

        # Binary
        if qtype == 'binary':
            py_pct = fc.get('prob_yes', 50.0)
            try:
                py = float(py_pct) / 100.0
            except Exception:
                return 0.0
            idx = _try_resolved_index(actual, 'binary', item)
            if idx is None:
                return 0.0
            probs = _normalize_probs([1.0 - py, py])
            if len(probs) != 2:
                return 0.0
            ln_p = _log(probs[idx])
            return float(100.0 / math.log(2.0) * (ln_p - math.log(0.5)))

        # Multiple choice
        if qtype == 'multiple_choice':
            # Determine number of options from prompt if available
            N = None
            try:
                msgs = item.get('messages') or []
                txt = ''
                if isinstance(msgs, list) and msgs:
                    txt = msgs[0].get('content') or ''
                m = re.search(r"Options:\s*(.+)", str(txt))
                if m:
                    names = [s.strip() for s in m.group(1).split(',')]
                    if names:
                        N = len(names)
            except Exception:
                pass
            # Collect Option_A.. in order
            probs = []
            max_keys = N if isinstance(N, int) and N > 0 else 26
            for i in range(max_keys):
                key = f'Option_{chr(ord("A")+i)}'
                try:
                    probs.append(float(fc.get(key, 0.0)))
                except Exception:
                    probs.append(0.0)
            # If N unknown, trim trailing zeros
            if not isinstance(N, int):
                while probs and probs[-1] == 0.0:
                    probs.pop()
            if not probs:
                return 0.0
            probs = _normalize_probs(probs)
            if not probs:
                return 0.0
            idx = _try_resolved_index(actual, 'multiple_choice', item)
            if idx is None or not (0 <= idx < len(probs)):
                return 0.0
            ln_p = _log(probs[idx])
            N_eff = max(2, len(probs))
            return float(100.0 / math.log(N_eff) * (ln_p - math.log(1.0 / N_eff)))

        # Numeric / discrete via percentiles -> CDF
        if qtype in ('numeric', 'discrete'):
            rmin, rmax = _parse_bounds_from_prompt(item)
            # support nested percentiles dict or flat pXX keys
            percs = None
            if isinstance(fc.get('percentiles'), dict):
                percs = fc.get('percentiles')
            else:
                # collect flat pXX keys under forecast
                percs = {k: v for k, v in fc.items() if re.fullmatch(r"p\s*\d+(?:\.\d+)?", str(k).lower().strip())}
            cdf = _percentiles_to_cdf(percs, rmin, rmax, n_points=201)
            if cdf is None:
                return 0.0
            score = _score_numeric_from_cdf(cdf, actual, rmin, rmax)
            return float(score) if score is not None else 0.0

        # Fallback if type not recognized
        return 0.0
    except Exception:
        return 0.0
"""

    return {
        "type": "multi",
        "graders": {
            "metaculus_python": {
                "type": "python",
                "name": "Metaculus-like scorer",
                "image_tag": "2025-05-08",
                "source": python_source,
            }
        },
        "calculate_output": "metaculus_python",
    }


def write_jsonl(lines: List[str], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")


def create_finetune_job(
    jsonl_path: Path,
    model: str,
    suffix: Optional[str] = None,
    rft: bool = False,
    validation_jsonl_path: Optional[Path] = None,
    grader_config: Optional[Dict[str, Any]] = None,
    response_format: Optional[Dict[str, Any]] = None,
    hyperparameters: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    try:
        from openai import OpenAI  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "openai package not installed. Install with `pip install openai` to use --upload"
        ) from e

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in the environment.")

    client = OpenAI(api_key=api_key)

    model_norm = model
    if rft and model.strip().lower() == "o4-mini":
        model_norm = "o4-mini-2025-04-16"

    with jsonl_path.open("rb") as f:
        uploaded_train = client.files.create(file=f, purpose="fine-tune")

    uploaded_val = None
    if validation_jsonl_path and validation_jsonl_path.exists():
        with validation_jsonl_path.open("rb") as f:
            uploaded_val = client.files.create(file=f, purpose="fine-tune")

    job_kwargs: Dict[str, Any] = {
        "training_file": uploaded_train.id,
        "model": model_norm,
    }
    if suffix:
        job_kwargs["suffix"] = suffix
    if uploaded_val is not None:
        job_kwargs["validation_file"] = uploaded_val.id

    if rft:
        if not grader_config:
            raise RuntimeError("RFT requested but no --grader config provided.")
        method: Dict[str, Any] = {
            "type": "reinforcement",
            "reinforcement": {"grader": grader_config},
        }
        if response_format:
            method["reinforcement"]["response_format"] = response_format
        if hyperparameters:
            method["reinforcement"]["hyperparameters"] = hyperparameters
        job_kwargs["method"] = method

    job = client.fine_tuning.jobs.create(**job_kwargs)
    out: Dict[str, Any] = {
        "training_file_id": uploaded_train.id,
        "job_id": job.id,
        "model": model_norm,
    }
    if uploaded_val is not None:
        out["validation_file_id"] = uploaded_val.id
    return out


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Prepare JSONL (debug) with only system+user messages."
    )
    p.add_argument(
        "raw_path", type=str, help="Path to raw completions JSON/JSONL file."
    )
    p.add_argument(
        "--out", type=str, default=None, help="Output JSONL path (default: <raw>.jsonl)"
    )
    p.add_argument(
        "--model", type=str, default="gpt-4o-mini", help="Base model (e.g., o4-mini)"
    )
    p.add_argument(
        "--upload", action="store_true", help="Upload files and create fine-tune job"
    )
    p.add_argument("--suffix", type=str, default=None, help="Optional job suffix")
    p.add_argument(
        "--rft",
        action="store_true",
        help="RFT shaping (default if model starts with o4-mini)",
    )
    p.add_argument("--grader", type=str, default=None, help="Path to RFT grader JSON")
    p.add_argument(
        "--response-format",
        type=str,
        default=None,
        help="Path to RFT response_format JSON",
    )
    p.add_argument(
        "--hyperparameters",
        type=str,
        default=None,
        help="Path to RFT hyperparameters JSON",
    )
    p.add_argument(
        "--val-split", type=float, default=0.0, help="Validation split fraction (RFT)"
    )
    p.add_argument(
        "--validation-raw", type=str, default=None, help="Raw file for validation set"
    )
    p.add_argument(
        "--validation-out",
        type=str,
        default=None,
        help="Path for validation JSONL output",
    )
    p.add_argument("--seed", type=int, default=1337, help="Seed for splitting")
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only keep the first N examples (for quick tests)",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    raw_path = Path(args.raw_path).expanduser().resolve()
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw file not found: {raw_path}")

    out_path = (
        Path(args.out).expanduser().resolve()
        if args.out
        else raw_path.with_suffix(".jsonl")
    )
    items = load_raw_items(raw_path)
    if not items:
        print(f"No items found in {raw_path}. Nothing to do.")
        return

    mode = (
        "rft" if (args.rft or str(args.model).lower().startswith("o4-mini")) else "sft"
    )

    # Detect input shape: if items have 'messages' (or 'final_completion'), treat as completions.
    # Otherwise, treat as questions file (e.g., evaluation/test.json).
    is_completions = any(
        isinstance(it.get("messages"), list)
        or isinstance(it.get("final_completion"), list)
        for it in items
    )
    if is_completions:
        lines, n = build_jsonl_records(
            items,
            mode=mode,
        )
    else:
        # Build prompts from questions; slice prior to fetching details to reduce API calls
        q_src = items
        if args.limit is not None and args.limit > 0:
            q_src = items[: args.limit]
        lines, n = build_records_from_questions(q_src, mode=mode)

    # Optional limit for quick testing
    if args.limit is not None and args.limit > 0:
        lines = lines[: args.limit]
        n = len(lines)

    # Optional validation dataset
    val_lines: List[str] = []
    val_n = 0
    if args.validation_raw:
        val_raw = Path(args.validation_raw).expanduser().resolve()
        if not val_raw.exists():
            raise FileNotFoundError(f"Validation raw file not found: {val_raw}")
        val_items = load_raw_items(val_raw)
        if is_completions:
            val_lines, val_n = build_jsonl_records(
                val_items,
                mode=mode,
            )
        else:
            val_lines, val_n = build_records_from_questions(val_items, mode=mode)
    elif args.val_split and args.val_split > 0.0:
        rng = random.Random(args.seed)
        idxs = list(range(len(lines)))
        rng.shuffle(idxs)
        cut = max(1, int(len(lines) * float(args.val_split)))
        val_idxs = set(idxs[:cut])
        new_lines: List[str] = []
        for i, line in enumerate(lines):
            if i in val_idxs:
                val_lines.append(line)
            else:
                new_lines.append(line)
        lines = new_lines
        n = len(lines)
        val_n = len(val_lines)

    write_jsonl(lines, out_path)
    print(f"Wrote {n} training examples to {out_path}")

    validation_out_path: Optional[Path] = None
    if val_lines:
        validation_out_path = (
            Path(args.validation_out).expanduser().resolve()
            if args.validation_out
            else out_path.with_name(out_path.stem + ".val.jsonl")
        )
        write_jsonl(val_lines, validation_out_path)
        print(f"Wrote {val_n} validation examples to {validation_out_path}")

    if mode == "rft":
        grader_config = default_rft_grader_config()
        response_format = default_rft_response_format()
        print("--- Response Format Schema ---")
        print(json.dumps(response_format, indent=2))
        print("--- Grader Schema ---")
        print(json.dumps(grader_config, indent=2))
        print("---------------------")

    if args.upload:
        try:
            grader_config = None
            if args.grader:
                grader_config = json.loads(
                    Path(args.grader).read_text(encoding="utf-8")
                )
            elif mode == "rft":
                grader_config = default_rft_grader_config()

            response_format = None
            if args.response_format:
                response_format = json.loads(
                    Path(args.response_format).read_text(encoding="utf-8")
                )
            elif mode == "rft":
                response_format = default_rft_response_format()
            hyperparameters = None
            if args.hyperparameters:
                hyperparameters = json.loads(
                    Path(args.hyperparameters).read_text(encoding="utf-8")
                )

            if (
                mode == "rft"
                and validation_out_path is None
                and not (args.val_split and args.val_split > 0.0)
                and not args.validation_raw
            ):
                rng = random.Random(args.seed)
                idxs = list(range(len(lines)))
                rng.shuffle(idxs)
                cut = max(1, int(len(lines) * 0.1))
                val_idxs = set(idxs[:cut])
                new_lines: List[str] = []
                val_lines2: List[str] = []
                for i, line in enumerate(lines):
                    if i in val_idxs:
                        val_lines2.append(line)
                    else:
                        new_lines.append(line)
                lines = new_lines
                n = len(lines)
                validation_out_path = out_path.with_name(out_path.stem + ".val.jsonl")
                write_jsonl(val_lines2, validation_out_path)
                print(
                    f"Wrote {len(val_lines2)} validation examples to {validation_out_path}"
                )

            result = create_finetune_job(
                out_path,
                model=args.model,
                suffix=args.suffix,
                rft=(mode == "rft"),
                validation_jsonl_path=validation_out_path,
                grader_config=grader_config,
                response_format=response_format,
                hyperparameters=hyperparameters,
            )
            print("Created fine-tune job:", json.dumps(result, indent=2))
        except Exception as e:
            print("Failed to create fine-tune job:", e)
            print(
                "The JSONL is prepared; you can upload/create the job later once configured."
            )


if __name__ == "__main__":
    main()
