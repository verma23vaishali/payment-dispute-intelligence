"""Run one step or the whole pipeline: `disputes all` or `disputes all --sample`."""
import argparse
import os
import shutil
import subprocess

from . import config


def dbt() -> None:
    env = {**os.environ, "DISPUTES_SILVER": str(config.SILVER),
           "DISPUTES_WAREHOUSE": str(config.WAREHOUSE)}
    folder = str(config.ROOT / "dbt")
    subprocess.run(["dbt", "build", "--project-dir", folder, "--profiles-dir", folder],
                   check=True, env=env)


def step(name: str):
    def call():
        from importlib import import_module

        import_module(f"disputes.{name}").run()
    return call


STEPS = {"ingest": step("ingest"), "transform": step("transform"), "dbt": dbt,
         "classify": step("classify"), "index": step("search"),
         "evaluate": step("evaluate"), "report": step("report")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=[*STEPS, "all", "ask"])
    parser.add_argument("question", nargs="?", help="only for `ask`")
    parser.add_argument("--sample", action="store_true", help="use small synthetic data")
    args = parser.parse_args()
    if args.step == "ask":
        if not args.question:
            parser.error("ask needs a question")
        from .answer import answer
        from .search import load_index

        print(answer(args.question, load_index())["answer"])
        return
    steps = dict(STEPS)
    if args.sample:
        steps["ingest"] = step("sample")
    if args.step in ("all", "ingest"):
        # Start clean so synthetic and real files never mix. Finished downloads are kept.
        for old in config.RAW.glob("*.csv"):
            old.unlink()
        shutil.rmtree(config.ARTIFACTS, ignore_errors=True)
    for name in STEPS if args.step == "all" else [args.step]:
        print(f"\n=== {name} ===", flush=True)
        steps[name]()


if __name__ == "__main__":
    main()
