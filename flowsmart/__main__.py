"""Run with python -m flowsmart from the repository root."""
import argparse
from . import study


def main():
    parser = argparse.ArgumentParser(description="FlowSmart offline experiments")
    parser.add_argument("action", choices=["pilot", "tune", "smoke", "standard", "full",
                                         "evaluate-frozen", "analyse", "figures", "report",
                                         "replay", "sensitivity", "verify", "calibrate",
                                         "reproduce-baseline"])
    parser.add_argument("--suite", default="standard", choices=["standard", "full"])
    parser.add_argument("--workers", type=int, choices=range(1, 17), default=2)
    parser.add_argument("--fresh", action="store_true", help="Write rerun to .build, preserving release rows")
    args = parser.parse_args()
    if args.workers == 1:
        # Single-worker mode also works where Windows disallows process pipes.
        from concurrent.futures import ThreadPoolExecutor
        study.ProcessPoolExecutor = ThreadPoolExecutor
    action = args.action
    if action in ("pilot", "tune"):
        getattr(study, action)()
    elif action in ("smoke", "standard", "full", "evaluate-frozen"):
        mode = args.suite if action == "evaluate-frozen" else action
        study.evaluate(mode, args.workers, args.fresh)
    elif action == "replay":
        study.replay(args.suite)
    elif action in ("calibrate", "reproduce-baseline"):
        import runpy
        runpy.run_module("flowsmart.legacy", run_name="__main__")
    elif action == "sensitivity":
        from .analysis import sensitivity
        sensitivity(args.suite)
    elif action == "verify":
        from .analysis import verify
        verify(args.suite, args.fresh)
    else:
        from .analysis import analyse
        analyse(args.suite)


if __name__ == "__main__":
    main()
