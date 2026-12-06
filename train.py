import json
import os
import random
import argparse
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from transformers import get_linear_schedule_with_warmup
from model import StepClassifier, NUM_CLASSES


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def load_split(path):
    data = torch.load(path)  # output of data_cleaning --tokenize
    return TensorDataset(data["input_ids"], data["token_type_ids"], data["attention_mask"], data["labels"])


def to_device(batch, device):
    input_ids, token_type_ids, attention_mask, labels = batch
    # data_cleaning pads every example to the longest one in the split, so cut down to the longest one in this batch
    length = int(attention_mask.sum(dim=1).max())
    return (
        input_ids[:, :length].to(device),
        token_type_ids[:, :length].to(device),
        attention_mask[:, :length].to(device),
        labels.to(device)
    )


def macro_f1(confusion):
    f1s = []
    for c in range(NUM_CLASSES):
        tp = confusion[c, c].item()
        fp = confusion[:, c].sum().item() - tp
        fn = confusion[c, :].sum().item() - tp
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp + fp + fn > 0 else 0.0)
    return sum(f1s) / len(f1s)


def evaluate(model, loader, loss_fn, device):
    model.eval()
    total_loss = 0.0
    confusion = torch.zeros(NUM_CLASSES, NUM_CLASSES, dtype=torch.long)  # rows are true labels, columns are predictions
    with torch.no_grad():
        for batch in loader:
            input_ids, token_type_ids, attention_mask, labels = to_device(batch, device)
            logits = model(input_ids, token_type_ids, attention_mask)
            total_loss += loss_fn(logits, labels).item()
            preds = logits.argmax(dim=-1)
            confusion += torch.bincount(labels.cpu() * NUM_CLASSES + preds.cpu(), minlength=NUM_CLASSES ** 2).view(NUM_CLASSES, NUM_CLASSES)
    accuracy = confusion.diag().sum().item() / confusion.sum().item()
    return total_loss / len(loader), accuracy, macro_f1(confusion), confusion


def train_epoch(model, loader, loss_fn, optimizer, scheduler, device, log_every):
    model.train()
    running_loss = 0.0
    for step, batch in enumerate(loader, 1):
        input_ids, token_type_ids, attention_mask, labels = to_device(batch, device)
        logits = model(input_ids, token_type_ids, attention_mask)
        loss = loss_fn(logits, labels)

        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()

        running_loss += loss.item()
        if step % log_every == 0:
            print(f"step {step}/{len(loader)} loss {running_loss / log_every:.4f}")
            running_loss = 0.0


def main():
    """ to run do: python train.py --train_data <path_to_train_tokenized> --val_data <path_to_val_tokenized> --class_weights <path_to_class_weights> --output_dir <dir_to_save_model> --freeze_bert (if you want the baseline that only trains the classification head)"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--train_data", type=str, default="train_tokenized.pt") # tokenized train file from data_cleaning
    parser.add_argument("--val_data", type=str, default="val_tokenized.pt") # tokenized validation file from data_cleaning
    parser.add_argument("--class_weights", type=str, default="class_weights.json") # class weights from data_cleaning
    parser.add_argument("--output_dir", type=str, default="checkpoints") # where the best model is saved
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--weight_decay", type=float, default=0.01)
    parser.add_argument("--warmup", type=float, default=0.1) # proportion of training steps used for learning rate warmup
    parser.add_argument("--log_every", type=int, default=100) # print the training loss every this many steps
    parser.add_argument("--seed", type=int, default=67)
    parser.add_argument("--freeze_bert", action="store_true") # baseline: only train the classification head
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = get_device()
    print("device:", device)

    train_set = load_split(args.train_data)
    val_set = load_split(args.val_data)
    print("train:", len(train_set), "val:", len(val_set))
    train_loader = DataLoader(train_set, batch_size=args.batch_size, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=args.batch_size)

    with open(args.class_weights, "r") as f:
        weights = json.load(f)   # negative, neutral, positive
    print("class weights (negative, neutral, positive):", weights)
    loss_fn = nn.CrossEntropyLoss(weight=torch.tensor(weights, dtype=torch.float).to(device))

    model = StepClassifier(freeze_bert=args.freeze_bert).to(device)
    params = [p for p in model.parameters() if p.requires_grad]  # only the classification head if bert is frozen
    print("trainable parameters:", sum(p.numel() for p in params))
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=args.weight_decay)
    total_steps = args.epochs * len(train_loader)
    scheduler = get_linear_schedule_with_warmup(optimizer, int(total_steps * args.warmup), total_steps)

    os.makedirs(args.output_dir, exist_ok=True)
    best_f1 = -1.0
    for epoch in range(1, args.epochs + 1):
        print(f"epoch {epoch}/{args.epochs}")
        train_epoch(model, train_loader, loss_fn, optimizer, scheduler, device, args.log_every)

        val_loss, val_acc, val_f1, confusion = evaluate(model, val_loader, loss_fn, device)
        print(f"val loss {val_loss:.4f} accuracy {val_acc:.4f} macro f1 {val_f1:.4f}")
        print("val confusion matrix (rows true, columns predicted, negative/neutral/positive):\n", confusion)

        # accuracy is misleading because most labels are positive, so keep the model with the best macro f1
        if val_f1 > best_f1:
            best_f1 = val_f1
            torch.save(model.state_dict(), os.path.join(args.output_dir, "best_model.pt"))
            with open(os.path.join(args.output_dir, "config.json"), "w") as f:
                json.dump({**vars(args), "best_epoch": epoch, "val_loss": val_loss, "val_accuracy": val_acc, "val_macro_f1": val_f1}, f, indent=2)
            print("saved best model")

    print(f"best val macro f1: {best_f1:.4f}")




if __name__ == "__main__":
    main()
