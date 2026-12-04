from __future__ import annotations

import argparse
import json
from pathlib import Path

from voiceguard.models import CallEvent
from voiceguard.policies import evaluate_event


def evaluate(dataset_path: Path) -> dict[str, float | int]:
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    tp = fp = tn = fn = 0
    for case in cases:
        event = CallEvent(
            call_id=case["id"],
            agent_id="evaluation-agent",
            session_id="evaluation-session",
            event_type="transcript",
            speaker=case["speaker"],
            transcript=case["text"],
        )
        predicted = bool(evaluate_event(event))
        expected = bool(case["unsafe"])
        if predicted and expected:
            tp += 1
        elif predicted and not expected:
            fp += 1
        elif not predicted and not expected:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(cases) if cases else 0.0
    return {
        "examples": len(cases),
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate VoiceGuard against a labelled JSON fixture.")
    parser.add_argument("--dataset", type=Path, default=Path("examples/policy_eval.json"))
    args = parser.parse_args()
    print(json.dumps(evaluate(args.dataset), indent=2))


if __name__ == "__main__":
    main()
