"""Evaluation benchmark script for Evidence AI.

Computes 4-class accuracy, precision, recall, macro F1, citation precision,
evidence coverage, latency, estimated cost, and an ASCII confusion matrix.
"""

import argparse
import json
import logging
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.verification_service import VerificationService

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("evidence_ai.evaluate")

CLASSES = ["Supported", "Contradicted", "Mixed Evidence", "Insufficient Evidence"]


def run_evaluation(dataset_path: str, limit: int = 10, refresh_cache: bool = False):
    """Run evaluation benchmark across labeled dataset."""
    print("=" * 80)
    print("EVIDENCE AI — FACT VERIFICATION EVALUATION BENCHMARK")
    print("=" * 80)

    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    if limit and limit > 0:
        dataset = dataset[:limit]

    print(f"Loaded {len(dataset)} labeled evaluation instances from {dataset_path}")
    print(f"Target evaluation classes: {CLASSES}\n")

    verifier = VerificationService()

    y_true = []
    y_pred = []

    total_citations_asserted = 0
    total_citations_verified = 0
    claims_with_evidence = 0
    total_time_sec = 0.0
    total_cost_usd = 0.0

    # Confusion matrix structure: cm[true_label][pred_label]
    cm = {c1: {c2: 0 for c2 in CLASSES} for c1 in CLASSES}

    for idx, item in enumerate(dataset):
        claim_id = item.get("id", f"item_{idx+1}")
        claim_text = item["claim"]
        true_label = item["ground_truth_label"]
        y_true.append(true_label)

        print(f"[{idx+1}/{len(dataset)}] Evaluating {claim_id}: \"{claim_text[:60]}...\"")
        start_time = time.time()

        try:
            res = verifier.process_analysis_request(
                input_type="claim",
                claim=claim_text,
                refresh_cache=refresh_cache,
            )
            elapsed = time.time() - start_time
            total_time_sec += elapsed

            claims_res = res.get("claims", [])
            primary_claim = claims_res[0] if claims_res else {}
            pred_label = primary_claim.get("assessment", "Insufficient Evidence")

            # Validate prediction label in 4 classes
            if pred_label not in CLASSES:
                pred_label = "Insufficient Evidence"

            y_pred.append(pred_label)
            cm[true_label][pred_label] += 1

            # Evidence coverage
            if primary_claim.get("supporting_evidence") or primary_claim.get("contradicting_evidence"):
                claims_with_evidence += 1

            # Citation metrics
            audit = res.get("citation_audit", {})
            total_citations_asserted += audit.get("total_citations_asserted", 0)
            total_citations_verified += audit.get("valid_citations_verified", 0)

            # Cost
            total_cost_usd += res.get("estimated_cost_usd", 0.0)

            print(f"   -> Ground Truth: {true_label:21} | Predicted: {pred_label:21} | Time: {elapsed:.2f}s")

        except Exception as e:
            print(f"   -> ERROR processing claim: {e}")
            y_pred.append("Insufficient Evidence")
            cm[true_label]["Insufficient Evidence"] += 1

    # Compute Metrics
    total = len(y_true)
    correct = sum(1 for yt, yp in zip(y_true, y_pred) if yt == yp)
    overall_accuracy = correct / total if total > 0 else 0.0

    # Per-class metrics
    class_metrics = {}
    f1_scores = []

    for cls in CLASSES:
        tp = cm[cls][cls]
        fp = sum(cm[other][cls] for other in CLASSES if other != cls)
        fn = sum(cm[cls][other] for other in CLASSES if other != cls)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        f1_scores.append(f1)
        class_metrics[cls] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": sum(cm[cls].values()),
        }

    macro_f1 = sum(f1_scores) / len(f1_scores) if f1_scores else 0.0
    citation_precision = (
        total_citations_verified / total_citations_asserted
        if total_citations_asserted > 0
        else 1.0
    )
    evidence_coverage = claims_with_evidence / total if total > 0 else 0.0
    avg_latency = total_time_sec / total if total > 0 else 0.0

    # Print Formatted Evaluation Report
    print("\n" + "=" * 80)
    print("EVALUATION RESULTS SUMMARY")
    print("=" * 80)
    print(f"Overall Four-Class Accuracy: {overall_accuracy * 100:.2f}% ({correct}/{total})")
    print(f"Macro F1-Score:              {macro_f1:.4f}")
    print(f"Citation Precision:          {citation_precision * 100:.2f}% ({total_citations_verified}/{total_citations_asserted})")
    print(f"Evidence Coverage:           {evidence_coverage * 100:.2f}% ({claims_with_evidence}/{total} claims backed by passages)")
    print(f"Average Processing Time:     {avg_latency:.2f} seconds / claim")
    print(f"Total Estimated API Cost:    ${total_cost_usd:.6f} USD")

    print("\nPer-Class Breakdown:")
    print(f"{'Class':<24} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10} | {'Support':<8}")
    print("-" * 72)
    for cls in CLASSES:
        m = class_metrics[cls]
        print(f"{cls:<24} | {m['precision']:<10.4f} | {m['recall']:<10.4f} | {m['f1']:<10.4f} | {m['support']:<8}")

    print("\nConfusion Matrix (Rows = Ground Truth, Columns = Predicted):")
    col_headers = [c[:8] for c in CLASSES]
    print(f"{'Actual \\ Pred':<22} | " + " | ".join(f"{h:>8}" for h in col_headers))
    print("-" * 65)
    for true_cls in CLASSES:
        row_str = " | ".join(f"{cm[true_cls][pred_cls]:>8}" for pred_cls in CLASSES)
        print(f"{true_cls:<22} | {row_str}")

    print("\n" + "-" * 80)
    print("Benchmark Dataset Limitations:")
    print(f"1. Dataset Size: {total} manually curated instances across scientific, health, and historical domains.")
    print("2. Search indices are dynamic; web retrieval reflects content at time of query.")
    print("3. When running in offline/mock mode, results reflect deterministic mock fixtures.")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Evidence AI evaluation benchmark.")
    parser.add_argument(
        "--dataset",
        type=str,
        default=str(Path(__file__).resolve().parent / "dataset.json"),
        help="Path to evaluation dataset JSON.",
    )
    parser.add_argument("--limit", type=int, default=8, help="Number of samples to evaluate.")
    parser.add_argument("--refresh-cache", action="store_true", help="Bypass search and analysis cache.")
    args = parser.parse_args()

    run_evaluation(args.dataset, limit=args.limit, refresh_cache=args.refresh_cache)
