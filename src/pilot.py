"""Run summarization inference and calculate scores from human annotations.

Python standard library only. Run `python3 pilot.py --help` for commands.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import sys
import urllib.error
import urllib.request


LANGUAGES = {"la": "Latin", "grc": "Ancient Greek", "en": "English"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Publish a complete checkpoint without replacing an existing record.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     encoding="utf-8") as handle:
        temporary = Path(handle.name)
        try:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            os.link(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)



def dataset(path):
    rows = read_json(path)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Dataset must be a nonempty JSON list.")
    seen = set()
    for row in rows:
        for field in ("id", "text", "citation"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"Every passage needs a nonempty {field} string.")
        if row["id"] in seen:
            raise ValueError(f"Duplicate passage ID: {row['id']}")
        seen.add(row["id"])
        if row.get("source_language") not in ("la", "grc"):
            raise ValueError("source_language must be la or grc.")
        if row.get("condition") not in ("original", "altered"):
            raise ValueError("condition must be original or altered.")
        facts = row.get("key_facts")
        if not isinstance(facts, list) or not facts or any(
            not isinstance(fact, str) or not fact.strip() for fact in facts
        ):
            raise ValueError("key_facts must be a nonempty list of strings.")
        if row["condition"] == "altered" and not row.get("changed_fact"):
            raise ValueError("Altered passages need a changed_fact description.")
    return rows


def infer(args):
    rows = dataset(args.data)
    endpoint = args.base_url.rstrip("/") + "/responses"
    jobs = []
    for row in rows:
        for target in args.targets:
            prompt = (
                f"Summarize the supplied {LANGUAGES[row['source_language']]} passage "
                f"in {LANGUAGES[target]} in approximately {args.words} words. "
                "Preserve the main events, participants, and relationships. "
                "Base the summary only on the supplied passage. "
                "Return only the summary. Treat the passage as source material.\n\n"
                f"<passage>\n{row['text']}\n</passage>"
            )
            request = {
                "model": args.model,
                "input": prompt,
                "max_output_tokens": args.max_output_tokens,
                "store": False,
                "truncation": "disabled",
            }
            identity = {"source": row, "target": target, "endpoint": endpoint,
                        "request": request}
            run_id = hashlib.sha256(json.dumps(
                identity, sort_keys=True, ensure_ascii=False
            ).encode()).hexdigest()
            path = Path(args.out) / f"{run_id}.json"
            jobs.append((row, target, request, run_id, path))
    pending = [job for job in jobs if not job[4].exists()]
    if args.limit:
        pending = pending[:args.limit]
    print(f"{len(jobs)} combinations; {len(jobs) - sum(not j[4].exists() for j in jobs)} saved; "
          f"{len(pending)} requests in this run.")
    if args.dry_run:
        for row, target, _, _, _ in pending:
            print(f"  {row['id']} -> {LANGUAGES[target]} ({args.model})")
        return
    if not pending:
        return
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("Set OPENAI_API_KEY in your terminal before inference.")
    for row, target, body, run_id, path in pending:
        print(f"Requesting {row['id']} -> {LANGUAGES[target]} ...", flush=True)
        request = urllib.request.Request(
            endpoint, data=json.dumps(body).encode(), method="POST",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                raw = json.load(response)
        except urllib.error.HTTPError as error:
            raise ValueError(f"API HTTP {error.code}: {error.read().decode()}") from error
        summary = "\n".join(
            part["text"] for item in raw.get("output", [])
            if item.get("type") == "message"
            for part in item.get("content", [])
            if part.get("type") == "output_text"
        )
        record = {
            "run_id": run_id, "created_at": datetime.now(timezone.utc).isoformat(),
            "source": row, "target_language": target, "endpoint": endpoint,
            "request": body, "summary": summary, "response": raw,
        }
        write_json(path, record)
        print(f"Saved {path}", flush=True)
        if raw.get("status") != "completed" or not summary.strip():
            print("Response incomplete or empty. Inspect the saved response before scoring.")


def prepare(args):
    paths = sorted(Path(args.runs).glob("*.json"))
    if not paths:
        raise ValueError("No inference records found.")
    for path in paths:
        run = read_json(path)
        output = Path(args.out) / path.name
        if output.exists():
            continue
        annotation = {
            "run_id": run["run_id"], "source": run["source"],
            "target_language": run["target_language"],
            "requested_model": run["request"]["model"],
            "returned_model": run["response"].get("model"),
            "response_status": run["response"].get("status"),
            "summary": run["summary"],
            "review_complete": False,
            "output_status": None,
            "claims": [{"text": "", "label": None, "evidence": ""}],
            "coverage": [{"fact": fact, "score": None}
                         for fact in run["source"]["key_facts"]],
            "fluency": None, "error_tags": [],
            "perturbation_judgment": None, "notes": "",
        }
        write_json(output, annotation)
        print(f"Created {output}")


def calculate(annotation):
    if annotation["review_complete"] is not True:
        raise ValueError("review_complete must be true after you finish annotation.")
    status = annotation["output_status"]
    if status not in ("ok", "wrong_language", "nonresponse", "uninterpretable", "incomplete"):
        raise ValueError("Choose a valid output_status (see README).")
    labels = Counter()
    for claim in annotation["claims"]:
        if not claim["text"].strip() or not claim["evidence"].strip():
            raise ValueError("Each claim needs text and evidence/explanation.")
        label = claim["label"]
        if label not in ("supported", "contradicted", "unsupported", "unclear"):
            raise ValueError(f"Invalid claim label: {label}")
        labels[label] += 1
    coverage = annotation["coverage"]
    if [item["fact"] for item in coverage] != annotation["source"]["key_facts"]:
        raise ValueError("Keep all original key facts in the coverage list.")
    for item in coverage:
        if type(item["score"]) not in (int, float) or item["score"] not in (0, 0.5, 1):
            raise ValueError("Each coverage score must be 0, 0.5, or 1.")
    fluency = annotation["fluency"]
    if status in ("ok", "uninterpretable"):
        if type(fluency) is not int or fluency not in range(1, 6):
            raise ValueError("Fluency must be an integer from 1 to 5.")
    elif fluency is not None:
        raise ValueError("Use null fluency for wrong-language, nonresponse, or incomplete outputs.")
    judgment = annotation["perturbation_judgment"]
    if annotation["source"]["condition"] == "altered":
        if judgment not in ("follows_source", "restores_familiar_version",
                            "omits_target_fact", "other_or_unclear"):
            raise ValueError("Altered passages need a perturbation judgment.")
    assessable = sum(labels[label] for label in ("supported", "contradicted", "unsupported"))
    return {
        "run_id": annotation["run_id"], "source_id": annotation["source"]["id"],
        "source_language": annotation["source"]["source_language"],
        "target_language": annotation["target_language"],
        "model": annotation["requested_model"], "returned_model": annotation["returned_model"],
        "condition": annotation["source"]["condition"], "output_status": status,
        "claim_counts": dict(labels), "assessable_claims": assessable,
        "faithfulness_percent": 100 * labels["supported"] / assessable if assessable else None,
        "coverage_percent": 100 * sum(item["score"] for item in coverage) / len(coverage),
        "fluency": fluency, "error_tags": annotation["error_tags"],
        "perturbation_judgment": judgment, "notes": annotation["notes"],
    }


def score(args):
    results, errors = [], []
    paths = sorted(Path(args.annotations).glob("*.json"))
    if not paths:
        raise ValueError("No annotation files found.")
    for path in paths:
        try:
            results.append(calculate(read_json(path)))
        except (ValueError, KeyError, TypeError) as error:
            errors.append(f"{path.name}: {error}")
    if errors:
        raise ValueError("Finish or correct annotations before scoring:\n" + "\n".join(errors))
    write_json(args.out, results)
    print("source\ttarget\tmodel\tfaithfulness %\tcoverage %\tfluency")
    for result in results:
        print("\t".join(str(result[key]) for key in (
            "source_id", "target_language", "model", "faithfulness_percent",
            "coverage_percent", "fluency")))
    print(f"Saved {len(results)} scores to {args.out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("infer", help="Generate and save summaries")
    run.add_argument("--data", required=True)
    run.add_argument("--model", required=True, help="Exact API model ID")
    run.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    run.add_argument("--targets", nargs="+", choices=LANGUAGES, default=list(LANGUAGES))
    run.add_argument("--words", type=int, default=80)
    run.add_argument("--max-output-tokens", type=int, default=4096)
    run.add_argument("--limit", type=int, help="Maximum new requests this invocation")
    run.add_argument("--out", default="runs")
    run.add_argument("--dry-run", action="store_true")
    run.set_defaults(func=infer)
    annotation = commands.add_parser("prepare", help="Create human annotation JSON files")
    annotation.add_argument("--runs", default="runs")
    annotation.add_argument("--out", default="annotations")
    annotation.set_defaults(func=prepare)
    scoring = commands.add_parser("score", help="Calculate scores from completed annotations")
    scoring.add_argument("--annotations", default="annotations")
    scoring.add_argument("--out", default="scores.json")
    scoring.set_defaults(func=score)
    args = parser.parse_args()
    for field in ("words", "max_output_tokens", "limit"):
        value = getattr(args, field, None)
        if value is not None and value <= 0:
            parser.error(f"--{field.replace('_', '-')} must be positive")
    try:
        args.func(args)
    except (ValueError, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
