import json
import os
import random
import argparse
import statistics
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import matplotlib
matplotlib.use("Agg")  # only saving figures, no window needed
import matplotlib.pyplot as plt
from model import StepClassifier, NUM_CLASSES
from train import get_device, load_split, evaluate, get_amp_dtype, to_device

CLASS_NAMES = ["negative", "neutral", "positive"]


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_model(run, device):
    # the best checkpoint train.py kept for this run
    config = load_json(os.path.join(run, "config.json"))
    model = StepClassifier(freeze_bert=config["freeze_bert"]).to(device)
    model.load_state_dict(torch.load(os.path.join(run, "best_model.pt"), map_location=device))
    return model


def predict(model, loader, device, amp_dtype):
    # predicted labels and class probabilities for every example, in the order of the loader
    model.eval()
    all_preds, all_probs = [], []
    with torch.no_grad():
        for batch in loader:
            input_ids, token_type_ids, attention_mask, _ = to_device(batch, device)
            with torch.autocast(device_type="cuda", dtype=amp_dtype, enabled=amp_dtype is not None):
                logits = model(input_ids, token_type_ids, attention_mask)
            probs = logits.float().softmax(dim=-1).cpu()
            all_preds.append(probs.argmax(dim=-1))
            all_probs.append(probs)
    return torch.cat(all_preds), torch.cat(all_probs)


def confusion_from(labels, preds):
    return torch.bincount(labels * NUM_CLASSES + preds, minlength=NUM_CLASSES ** 2).view(NUM_CLASSES, NUM_CLASSES).tolist()


def accuracy_and_f1(confusion):
    total = sum(sum(row) for row in confusion)
    accuracy = sum(confusion[c][c] for c in range(NUM_CLASSES)) / total
    return accuracy, sum(m["f1"] for m in per_class_metrics(confusion).values()) / NUM_CLASSES


def per_class_metrics(confusion):
    metrics = {}
    for c, name in enumerate(CLASS_NAMES):
        tp = confusion[c][c]
        fp = sum(row[c] for row in confusion) - tp
        fn = sum(confusion[c]) - tp
        precision = tp / (tp + fp) if tp + fp > 0 else 0.0
        recall = tp / (tp + fn) if tp + fn > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
        metrics[name] = {"precision": precision, "recall": recall, "f1": f1, "support": sum(confusion[c])}
    return metrics


def print_metrics(name, accuracy, macro_f1, confusion):
    print(f"{name}: accuracy {accuracy:.4f} macro f1 {macro_f1:.4f}")
    for label, m in per_class_metrics(confusion).items():
        print(f"    {label:<9} precision {m['precision']:.4f} recall {m['recall']:.4f} f1 {m['f1']:.4f} support {m['support']}")


def plot_curves(histories, path):
    fig, (ax_loss, ax_f1) = plt.subplots(1, 2, figsize=(12, 4.5))
    for i, (name, history) in enumerate(histories.items()):
        color = f"C{i}"
        ax_loss.plot([h["epoch"] for h in history["train"]], [h["loss"] for h in history["train"]], color=color, alpha=0.4, label=f"{name} train")
        ax_loss.plot([h["epoch"] for h in history["val"]], [h["loss"] for h in history["val"]], color=color, marker="o", label=f"{name} val")
        ax_f1.plot([h["epoch"] for h in history["val"]], [h["macro_f1"] for h in history["val"]], color=color, marker="o", label=name)
    ax_loss.set_xlabel("epoch")
    ax_loss.set_ylabel("cross entropy loss")
    ax_loss.set_title("training and validation loss")
    ax_loss.legend(fontsize=8)
    ax_f1.set_xlabel("epoch")
    ax_f1.set_ylabel("macro f1")
    ax_f1.set_title("validation macro f1")
    ax_f1.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_metric_curves(histories, path):
    # validation accuracy and per class f1 over training
    fig, axes = plt.subplots(1, 1 + len(CLASS_NAMES), figsize=(5 * (1 + len(CLASS_NAMES)), 4.5))
    ax_acc, ax_classes = axes[0], axes[1:]
    for i, (name, history) in enumerate(histories.items()):
        color = f"C{i}"
        epochs = [h["epoch"] for h in history["val"]]
        ax_acc.plot(epochs, [h["accuracy"] for h in history["val"]], color=color, marker="o", label=name)
        per_class = [per_class_metrics(h["confusion"]) for h in history["val"]]
        for ax, label in zip(ax_classes, CLASS_NAMES):
            ax.plot(epochs, [m[label]["f1"] for m in per_class], color=color, marker="o", label=name)

    confusion = next(iter(histories.values()))["val"][0]["confusion"]
    majority = max(sum(row) for row in confusion) / sum(sum(row) for row in confusion)
    ax_acc.axhline(majority, color="gray", linestyle="--", label=f"majority class ({majority:.3f})")
    ax_acc.set_xlabel("epoch")
    ax_acc.set_ylabel("accuracy")
    ax_acc.set_title("validation accuracy")
    ax_acc.legend(fontsize=8)
    for ax, label in zip(ax_classes, CLASS_NAMES):
        ax.set_xlabel("epoch")
        ax.set_ylabel("f1")
        ax.set_title(f"validation f1: {label}")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_train_vs_val(results, path):
    # accuracy, macro f1 and per class f1 of the best checkpoint on train vs validation, to show overfitting
    names = [name for name in results if "train" in results[name]]
    metrics = ["accuracy", "macro_f1"] + [f"f1 {label}" for label in CLASS_NAMES]

    def values(split):
        return [split["accuracy"], split["macro_f1"]] + [split["per_class"][label]["f1"] for label in CLASS_NAMES]

    fig, axes = plt.subplots(1, len(names), figsize=(6 * len(names), 4.5), squeeze=False)
    x = torch.arange(len(metrics)).tolist()
    for ax, name in zip(axes[0], names):
        for offset, split, color in [(-0.2, "train", "C0"), (0.2, "val", "C1")]:
            heights = values(results[name][split])
            bars = ax.bar([i + offset for i in x], heights, width=0.4, color=color, label=split)
            ax.bar_label(bars, fmt="%.2f", fontsize=7)
        ax.set_xticks(x, metrics, rotation=20)
        ax.set_ylim(0, 1)
        ax.set_title(f"{name}: train vs validation")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_misclassified(name, examples, labels, preds, probs, per_pair, path, seed=0):
    # a few random validation examples for every pair the model got wrong.
    rng = random.Random(seed)
    lines = [f"# {name}: misclassified validation examples", "",
             f"{per_pair} random examples for each kind of mistake (true label -> predicted label), out of {len(labels)} validation examples.",
             "p(...) are the model's probabilities for negative / neutral / positive.", ""]
    for true in range(NUM_CLASSES):
        for pred in range(NUM_CLASSES):
            if true == pred:
                continue
            idx = ((labels == true) & (preds == pred)).nonzero().flatten().tolist()
            chosen = rng.sample(idx, min(per_pair, len(idx)))
            chosen.sort(key=lambda i: -probs[i, pred].item())
            lines += [f"## true {CLASS_NAMES[true]} -> predicted {CLASS_NAMES[pred]} ({len(idx)} examples in total)", ""]
            for k, i in enumerate(chosen, 1):
                ex = examples[i]
                p = " / ".join(f"{v:.2f}" for v in probs[i].tolist())
                lines += [f"### {k}. example {i} (problem id {ex['problem_id']}), p({p})", "",
                          f"**Problem:** {ex['problem']}", ""]
                if ex["context"]:
                    shown = ex["context"][-2:]
                    skipped = len(ex["context"]) - len(shown)
                    lines.append(f"**Previous steps** ({len(ex['context'])} in total" + (f", the first {skipped} are not shown" if skipped else "") + "):")
                    lines += [f"> {step}" for step in shown]
                    lines.append("")
                else:
                    lines += ["**Previous steps:** none, this is the first step", ""]
                lines += [f"**Step being rated:** {ex['step']}", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def summarize_runs(results, split):
    # mean and standard deviation over runs, for runs of the same configuration with different seeds
    summary = {}
    keys = {"accuracy": lambda r: r["accuracy"], "macro_f1": lambda r: r["macro_f1"]}
    keys.update({f"f1_{label}": (lambda r, label=label: r["per_class"][label]["f1"]) for label in CLASS_NAMES})
    for key, get in keys.items():
        values = [get(results[name][split]) for name in results if split in results[name]]
        summary[key] = {"mean": statistics.mean(values), "std": statistics.stdev(values) if len(values) > 1 else 0.0, "n": len(values)}
    return summary


def plot_confusion(confusion, title, path):
    counts = torch.tensor(confusion, dtype=torch.float)
    normalized = counts / counts.sum(dim=1, keepdim=True).clamp(min=1)
    fig, ax = plt.subplots(figsize=(5, 4.5))
    im = ax.imshow(normalized, cmap="Blues", vmin=0, vmax=1)
    for r in range(len(CLASS_NAMES)):
        for c in range(len(CLASS_NAMES)):
            color = "white" if normalized[r, c] > 0.5 else "black"
            ax.text(c, r, f"{normalized[r, c]:.2f}\n({int(counts[r, c])})", ha="center", va="center", color=color, fontsize=9)
    ax.set_xticks(range(len(CLASS_NAMES)), CLASS_NAMES)
    ax.set_yticks(range(len(CLASS_NAMES)), CLASS_NAMES)
    ax.set_xlabel("predicted")
    ax.set_ylabel("true")
    ax.set_title(title)
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    """ run this as follows: python evaluate.py --runs run_dir run_dir ... --output_dir dir_for_results --test (only once the final model is picked)
    optional: --train_metrics (best checkpoint on the train set), --misclassified N (examples of mistakes on validation), --seeds (mean and std over the runs)"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=str, nargs="+", required=True) # output_dirs from train.py to compare
    parser.add_argument("--output_dir", type=str, default="results") # where the plots and results are saved
    parser.add_argument("--test", action="store_true") # also evaluate the best checkpoint of each run on the test set
    parser.add_argument("--test_data", type=str, default="test_tokenized.pt") # tokenized test file from data_cleaning
    parser.add_argument("--train_metrics", action="store_true") # also evaluate the best checkpoint of each run on the train set, to compare with validation
    parser.add_argument("--train_data", type=str, default="train_tokenized.pt") # tokenized train file from data_cleaning
    parser.add_argument("--misclassified", type=int, default=0) # write this many validation mistakes per (true, predicted) pair for each run, 0 for none
    parser.add_argument("--val_data", type=str, default="val_tokenized.pt") # tokenized validation file from data_cleaning
    parser.add_argument("--val_text", type=str, default="val.jsonl") # the validation examples as text, same order as val_data
    parser.add_argument("--batch_size", type=int, default=64)
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    histories = {os.path.basename(os.path.normpath(run)): load_json(os.path.join(run, "history.json")) for run in args.runs}
    results = {}

    # validation results come from the history train.py saved
    for name, history in histories.items():
        best = max(history["val"], key=lambda h: h["macro_f1"])  # the checkpoint train.py kept
        print_metrics(f"{name} val (epoch {best['epoch']:.2f})", best["accuracy"], best["macro_f1"], best["confusion"])
        plot_confusion(best["confusion"], f"{name} validation", os.path.join(args.output_dir, f"{name}_val_confusion.png"))
        results[name] = {"val": {"epoch": best["epoch"], "accuracy": best["accuracy"], "macro_f1": best["macro_f1"], "confusion": best["confusion"], "per_class": per_class_metrics(best["confusion"])}}

    plot_curves(histories, os.path.join(args.output_dir, "curves.png"))
    plot_metric_curves(histories, os.path.join(args.output_dir, "metric_curves.png"))

    device = get_device()
    amp_dtype = get_amp_dtype(device, False)

    if args.train_metrics:
        # the best checkpoint on the whole train set, in eval mode, so it can be compared with validation
        train_set = load_split(args.train_data)
        train_loader = DataLoader(train_set, batch_size=args.batch_size * 2)
        labels = train_set.tensors[3]
        for run in args.runs:
            name = os.path.basename(os.path.normpath(run))
            preds, _ = predict(load_model(run, device), train_loader, device, amp_dtype)
            confusion = confusion_from(labels, preds)
            accuracy, f1 = accuracy_and_f1(confusion)
            print_metrics(f"{name} train", accuracy, f1, confusion)
            results[name]["train"] = {"accuracy": accuracy, "macro_f1": f1, "confusion": confusion, "per_class": per_class_metrics(confusion)}
        plot_train_vs_val(results, os.path.join(args.output_dir, "train_vs_val.png"))

    if args.misclassified > 0:
        val_set = load_split(args.val_data)
        val_loader = DataLoader(val_set, batch_size=args.batch_size * 2)
        labels = val_set.tensors[3]
        examples = load_jsonl(args.val_text)
        assert len(examples) == len(labels), f"{args.val_text} has {len(examples)} examples but {args.val_data} has {len(labels)}"
        for run in args.runs:
            name = os.path.basename(os.path.normpath(run))
            preds, probs = predict(load_model(run, device), val_loader, device, amp_dtype)
            path = os.path.join(args.output_dir, f"{name}_misclassified.md")
            write_misclassified(name, examples, labels, preds, probs, args.misclassified, path)
            print("saved misclassified examples to", path)

    if args.test:
        test_loader = DataLoader(load_split(args.test_data), batch_size=args.batch_size)
        loss_fn = nn.CrossEntropyLoss()  # unweighted, the test loss is only reported
        for run in args.runs:
            name = os.path.basename(os.path.normpath(run))
            model = load_model(run, device)
            test_loss, test_acc, test_f1, confusion = evaluate(model, test_loader, loss_fn, device)
            confusion = confusion.tolist()
            print_metrics(f"{name} test", test_acc, test_f1, confusion)
            plot_confusion(confusion, f"{name} test", os.path.join(args.output_dir, f"{name}_test_confusion.png"))
            results[name]["test"] = {"loss": test_loss, "accuracy": test_acc, "macro_f1": test_f1, "confusion": confusion, "per_class": per_class_metrics(confusion)}

    if args.seeds:
        summary = {split: summarize_runs(results, split) for split in ["val", "train", "test"] if any(split in r for r in results.values())}
        for split, metrics in summary.items():
            print(f"mean over {len(results)} seeds, {split}: " + ", ".join(f"{k} {v['mean']:.4f} +- {v['std']:.4f}" for k, v in metrics.items()))
        results = {"runs": results, "mean_std": summary}

    with open(os.path.join(args.output_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("saved plots and results to", args.output_dir)




if __name__ == "__main__":
    main()
