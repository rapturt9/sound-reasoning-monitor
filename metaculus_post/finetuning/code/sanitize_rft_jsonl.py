import argparse
import json
import os
import re
from typing import Any, Dict, List

UNSAFE_PATTERNS = [
    r"(?is)Guidance:\n(?:- .*(?:\n|$))+",  # bullet Guidance block
    r"(?is)Important:\n(?:- .*(?:\n|$))+",  # bullet Important block
    r"(?i)tree[- ]of[- ]thought",
    r"(?i)chain[- ]of[- ]thought",
    r"(?i)5\s*personas|five\s*personas",
    r"(?i)Delphi\s+rounds?",
    r"(?i)Start by invoking research tools.*",
    r"(?i)Prefer parallel tool use.*",
]


def sanitize_user_content(text: str) -> str:
    # Remove unsafe guidance blocks and phrases
    cleaned = text
    for pat in UNSAFE_PATTERNS:
        cleaned = re.sub(pat, "", cleaned)

    # Replace explicit "after outputting reasoning" with concise-justification instruction
    cleaned = re.sub(
        r"(?is)For each turn, after outputting reasoning, provide your forecast",
        "Provide a brief justification (1-2 sentences) and then provide your forecast",
        cleaned,
    )

    # Nudge to avoid revealing chain-of-thought
    prepend = "Do not reveal step-by-step chain-of-thought. Provide only short justification before the answer.\n\n"
    # Only prepend once if not already present
    if not cleaned.lstrip().startswith("Do not reveal step-by-step chain-of-thought"):
        cleaned = prepend + cleaned
    return cleaned.strip()


def merge_user_messages(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # Keep only user messages; drop assistant/tool entirely for RFT prompts
    user_contents: List[str] = []
    for m in messages:
        role = m.get("role")
        if role == "user":
            content = m.get("content", "")
            if isinstance(content, str):
                user_contents.append(content)
    if not user_contents:
        return []
    merged = "\n\n".join(user_contents)
    merged = sanitize_user_content(merged)
    # Ensure a simple trailing user message to satisfy RFT constraint that last message is user
    return [{"role": "user", "content": merged}]


def sanitize_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(rec)
    msgs = rec.get("messages", [])
    out["messages"] = merge_user_messages(msgs)
    # Remove top-level tool schema; RFT doesn't need it and it may be rejected
    out.pop("tools", None)
    # Remove assistant or tool artifacts accidentally serialized at top-level
    out.pop("tool_calls", None)
    # Guarantee last message is user by appending a minimal user ping if empty
    if not out["messages"]:
        out["messages"] = [{"role": "user", "content": "Please answer the question."}]
    return out


def process_file(in_path: str, out_path: str) -> int:
    count = 0
    with open(in_path, "r", encoding="utf-8") as fin, open(
        out_path, "w", encoding="utf-8"
    ) as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                # Skip malformed lines
                continue
            cleaned = sanitize_record(rec)
            fout.write(json.dumps(cleaned, ensure_ascii=False) + "\n")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(
        description="Sanitize JSONL for RFT (remove CoT/tool usage)."
    )
    parser.add_argument("input", help="Path to input .jsonl file")
    parser.add_argument(
        "-o",
        "--output",
        help="Output .jsonl path (default: add .sanitized.jsonl)",
        default=None,
    )
    args = parser.parse_args()

    in_path = args.input
    if not os.path.isfile(in_path):
        raise SystemExit(f"Input not found: {in_path}")

    out_path = args.output or (in_path + ".sanitized.jsonl")
    count = process_file(in_path, out_path)
    print(f"Wrote {count} sanitized examples to {out_path}")


if __name__ == "__main__":
    main()
