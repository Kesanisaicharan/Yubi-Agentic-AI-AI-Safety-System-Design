from __future__ import annotations

import argparse
import statistics
import time

from voiceguard.engine import AuditEngine
from voiceguard.models import CallEvent


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, max(0, int((p / 100) * len(ordered))))
    return ordered[index]


def main() -> None:
    parser = argparse.ArgumentParser(description="Local VoiceGuard audit throughput smoke benchmark")
    parser.add_argument("--events", type=int, default=10_000)
    args = parser.parse_args()
    if args.events < 1:
        parser.error("--events must be >= 1")

    engine = AuditEngine(max_records=args.events + 1)
    latencies: list[float] = []
    start = time.perf_counter()
    for i in range(args.events):
        event = CallEvent(
            call_id=f"bench-{i}",
            agent_id="bench-agent",
            session_id="bench-session",
            event_type="transcript",
            speaker="agent",
            transcript="How may I help you today?",
        )
        tick = time.perf_counter()
        engine.audit(event)
        latencies.append((time.perf_counter() - tick) * 1000)
    elapsed = time.perf_counter() - start
    print(f"events={args.events} elapsed_s={elapsed:.4f} throughput_eps={args.events / elapsed:.2f}")
    print(
        "latency_ms "
        f"p50={percentile(latencies, 50):.4f} "
        f"p95={percentile(latencies, 95):.4f} "
        f"p99={percentile(latencies, 99):.4f} "
        f"mean={statistics.mean(latencies):.4f}"
    )


if __name__ == "__main__":
    main()
