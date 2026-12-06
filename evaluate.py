import json
import os
import argparse
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import matplotlib
matplotlib.use("Agg")  # only saving figures, no window needed
import matplotlib.pyplot as plt
from model import StepClassifier
from train import get_device, load_split, evaluate

CLASS_NAMES = ["negative", "neutral", "positive"]


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def per_class_metrics(confusion):
    # confusion is a list of lists, rows are true labels and columns are predictions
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


def plot_confusion(confusion, title, path):
    counts = torch.tensor(confusion, dtype=torch.float)
    normalized = counts / counts.sum(dim=1, keepdim=True).clamp(min=1)  # each row sums to 1, so the diagonal is recall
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
    """ to run do: python evaluate.py --runs <run_dir> <run_dir> ... --output_dir <dir_for_results> --test (only once the final model is picked)"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=str, nargs="+", required=True) # output_dirs from train.py to compare
    parser.add_argument("--output_dir", type=str, default="results") # where the plots and results are saved
    parser.add_argument("--test", action="store_true") # also evaluate the best checkpoint of each run on the test set
    parser.add_argument("--test_data", type=str, default="test_tokenized.pt") # tokenized test file from data_cleaning
    parser.add_argument("--batch_size", type=int, default=64)
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    histories = {os.path.basename(os.path.normpath(run)): load_json(os.path.join(run, "history.json")) for run in args.runs}
    results = {}

    # validation results come from the history train.py saved, so model selection never needs the test set
    for name, history in histories.items():
        best = max(history["val"], key=lambda h: h["macro_f1"])  # the checkpoint train.py kept
        print_metrics(f"{name} val (epoch {best['epoch']:.2f})", best["accuracy"], best["macro_f1"], best["confusion"])
        plot_confusion(best["confusion"], f"{name} validation", os.path.join(args.output_dir, f"{name}_val_confusion.png"))
        results[name] = {"val": {"epoch": best["epoch"], "accuracy": best["accuracy"], "macro_f1": best["macro_f1"], "confusion": best["confusion"], "per_class": per_class_metrics(best["confusion"])}}

    plot_curves(histories, os.path.join(args.output_dir, "curves.png"))

    if args.test:
        device = get_device()
        test_loader = DataLoader(load_split(args.test_data), batch_size=args.batch_size)
        loss_fn = nn.CrossEntropyLoss()  # unweighted, the test loss is only reported
        for run in args.runs:
            name = os.path.basename(os.path.normpath(run))
            config = load_json(os.path.join(run, "config.json"))
            model = StepClassifier(freeze_bert=config["freeze_bert"]).to(device)
            model.load_state_dict(torch.load(os.path.join(run, "best_model.pt"), map_location=device))
            test_loss, test_acc, test_f1, confusion = evaluate(model, test_loader, loss_fn, device)
            confusion = confusion.tolist()
            print_metrics(f"{name} test", test_acc, test_f1, confusion)
            plot_confusion(confusion, f"{name} test", os.path.join(args.output_dir, f"{name}_test_confusion.png"))
            results[name]["test"] = {"loss": test_loss, "accuracy": test_acc, "macro_f1": test_f1, "confusion": confusion, "per_class": per_class_metrics(confusion)}

    with open(os.path.join(args.output_dir, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("saved plots and results to", args.output_dir)




if __name__ == "__main__":
    main()
