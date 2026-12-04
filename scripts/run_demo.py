import json
from pathlib import Path

from voiceguard.engine import AuditEngine
from voiceguard.models import CallEvent


def main() -> None:
    engine = AuditEngine()
    events = json.loads(Path("examples/sample_events.json").read_text(encoding="utf-8"))
    for payload in events:
        result = engine.audit(CallEvent(**payload))
        print(json.dumps(result.model_dump(mode="json"), indent=2))
    print("Metrics:", engine.metrics())


if __name__ == "__main__":
    main()
