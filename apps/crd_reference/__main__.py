"""Run from the repository root. Offline unless a write mode is explicit."""

import argparse
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from connectathon.crd_bed import Stop, check, scenario

from .local import Endpoint, Evidence
from .run import run

IMAGE = "sha256:6c2193d66f532a91651de0ff903ebcc2dc452bbdbe1ff45367570a8b9f3b5969"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=["preview", "qualify", "pair"], nargs="?", default="preview"
    )
    parser.add_argument(
        "--isolated-namespace",
        help="Confirm this disposable local IRIS namespace contains synthetic data only. Writes will remain.",
    )
    parser.add_argument("--output", type=Path, default=Path.home() / "crd-p1-evidence")
    args = parser.parse_args()
    day = datetime.now(timezone.utc).date()
    live = args.mode != "preview"
    user = os.getenv("IRIS_FHIR_USER", "") if live else ""
    password = os.getenv("IRIS_FHIR_PASSWORD", "") if live else ""
    ev = Evidence(args.output, user, password)
    print(ev.path)
    try:
        ev.event("start", mode=args.mode, utc_date=day.isoformat())
        if not live:
            for label in ("A", "B"):
                ev.save(label + "-preview", scenario(label, "preview", day))
        else:
            check(
                args.isolated_namespace and user and password and ":" not in user,
                "isolated namespace and IRIS credentials required",
            )
            image = subprocess.run(
                [
                    "docker",
                    "inspect",
                    "-f",
                    "{{.Image}} {{.State.Running}}",
                    "crd-p01-f99fdd3",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            ).stdout.strip()
            check(image == IMAGE + " true", "unexpected payer image or state")
            ev.event("payer.image", image=IMAGE)
            run(
                Endpoint(ev, args.isolated_namespace),
                Endpoint(ev),
                ev,
                day,
                pair=args.mode == "pair",
            )
    except Exception as exc:  # noqa: BLE001 - never log raw transport exceptions
        reason = str(exc) if isinstance(exc, Stop) else type(exc).__name__
        ev.event("failed", reason=reason)
        print("Stopped:", reason)
        return 1
    ev.event("complete", mode=args.mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
