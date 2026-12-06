import json
import os
import random
import argparse
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader, Subset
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


def get_amp_dtype(device, no_amp):
    # mixed precision only on cuda: bfloat16 if the gpu supports it (A100, L4), otherwise float16 (T4)
    if no_amp or device.type != "cuda":
        return None
    return torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16


def to_device(batch, device):
    input_ids, token_type_ids, attention_mask, labels = batch
    # data_cleaning pads every example to the longest one in the split, so we cut down to the longest one in this batch
    length = int(attention_mask.sum(dim=1).max())
    # data_cleaning saves small dtypes to save memory, bert's embeddings need long
    return (
        input_ids[:, :length].long().to(device),
        token_type_ids[:, :length].long().to(device),
        attention_mask[:, :length].long().to(device),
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


def evaluate(model, loader, loss_fn, device, amp_dtype=None):
    model.eval()
    total_loss = 0.0
    confusion = torch.zeros(NUM_CLASSES, NUM_CLASSES, dtype=torch.long)  # rows are true labels, columns are predictions
    with torch.no_grad():
        for batch in loader:
            input_ids, token_type_ids, attention_mask, labels = to_device(batch, device)
            with torch.autocast(device_type="cuda", dtype=amp_dtype, enabled=amp_dtype is not None):
                logits = model(input_ids, token_type_ids, attention_mask)
            total_loss += loss_fn(logits.float(), labels).item()
            preds = logits.argmax(dim=-1)
            confusion += torch.bincount(labels.cpu() * NUM_CLASSES + preds.cpu(), minlength=NUM_CLASSES ** 2).view(NUM_CLASSES, NUM_CLASSES)
    accuracy = confusion.diag().sum().item() / confusion.sum().item()
    return total_loss / len(loader), accuracy, macro_f1(confusion), confusion


def train_epoch(model, loader, loss_fn, optimizer, scheduler, scaler, amp_dtype, device, log_every, eval_every, history, global_step, validate):
    model.train()
    running_loss = 0.0
    for step, batch in enumerate(loader, 1):
        input_ids, token_type_ids, attention_mask, labels = to_device(batch, device)
        with torch.autocast(device_type="cuda", dtype=amp_dtype, enabled=amp_dtype is not None):
            logits = model(input_ids, token_type_ids, attention_mask)
        loss = loss_fn(logits.float(), labels)  # loss in float32 for stability

        optimizer.zero_grad()
        scaler.scale(loss).backward()  # the scaler only does something for float16, it is a no op otherwise
        scaler.unscale_(optimizer)  # unscale before clipping so the clip threshold is on the real gradients
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()

        global_step += 1
        running_loss += loss.item()
        if step % log_every == 0:
            print(f"step {step}/{len(loader)} loss {running_loss / log_every:.4f}")
            history["train"].append({"step": global_step, "epoch": global_step / len(loader), "loss": running_loss / log_every})
            running_loss = 0.0

        # validate in the middle of the epoch too, skipping the last step because main validates at the end of every epoch
        if eval_every > 0 and global_step % eval_every == 0 and step != len(loader):
            validate(global_step)
            model.train()
    return global_step


def main():
    """ A script so that we can run various experiments easily: python train.py --train_data path_to_train_tokenized --val_data path_to_val_tokenized --class_weights path_to_class_weights --output_dir dir_to_save_model --freeze_bert (if we want the baseline that only trains the classification head)"""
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
    parser.add_argument("--log_every", type=int, default=100) # print and log the training loss every this many steps
    parser.add_argument("--eval_every", type=int, default=0) # also validate every this many steps, this is so that we can have enough validation curve points given we are training on a small number of epochs.
    parser.add_argument("--seed", type=int, default=67)
    parser.add_argument("--freeze_bert", action="store_true") # baseline: only train the classification head
    parser.add_argument("--train_fraction", type=float, default=1.0) # train on a random fraction of the train set, for hyperparameter search
    parser.add_argument("--no_class_weights", action="store_true") # plain cross entropy, to compare against class weights
    parser.add_argument("--no_amp", action="store_true") # turn off mixed precision, which is on by default on cuda
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = get_device()
    amp_dtype = get_amp_dtype(device, args.no_amp)
    scaler = torch.amp.GradScaler("cuda", enabled=amp_dtype == torch.float16)  # float16 needs loss scaling so small gradients do not underflow, bfloat16 does not
    print("device:", device, "mixed precision:", amp_dtype)

    train_set = load_split(args.train_data)
    val_set = load_split(args.val_data)
    if args.train_fraction < 1.0:
        generator = torch.Generator().manual_seed(args.seed)  # same subset for every run with the same seed
        indices = torch.randperm(len(train_set), generator=generator)[:int(len(train_set) * args.train_fraction)]
        train_set = Subset(train_set, indices.tolist())
    print("train:", len(train_set), "val:", len(val_set))
    train_loader = DataLoader(train_set, batch_size=args.batch_size, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=args.batch_size)

    if args.no_class_weights:
        print("no class weights")
        loss_fn = nn.CrossEntropyLoss()
    else:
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
    history = {"steps_per_epoch": len(train_loader), "train": [], "val": []}
    best_f1 = -1.0

    def validate(global_step):
        nonlocal best_f1
        epoch = global_step / len(train_loader)
        val_loss, val_acc, val_f1, confusion = evaluate(model, val_loader, loss_fn, device, amp_dtype)
        print(f"val at epoch {epoch:.2f} loss {val_loss:.4f} accuracy {val_acc:.4f} macro f1 {val_f1:.4f}")
        print("val confusion matrix (rows true, columns predicted, negative/neutral/positive):\n", confusion)

        history["val"].append({"step": global_step, "epoch": epoch, "loss": val_loss, "accuracy": val_acc, "macro_f1": val_f1, "confusion": confusion.tolist()})
        with open(os.path.join(args.output_dir, "history.json"), "w") as f:
            json.dump(history, f)  # rewritten after every validation so a crashed run still keeps its history; this is so that we can generate plots later

        # accuracy is misleading because most labels are positive, so we keep the model with the best macro f1
        if val_f1 > best_f1:
            best_f1 = val_f1
            torch.save(model.state_dict(), os.path.join(args.output_dir, "best_model.pt"))
            with open(os.path.join(args.output_dir, "config.json"), "w") as f:
                json.dump({**vars(args), "amp_dtype": str(amp_dtype), "best_step": global_step, "best_epoch": epoch, "val_loss": val_loss, "val_accuracy": val_acc, "val_macro_f1": val_f1}, f, indent=2)
            print("saved best model")

    global_step = 0
    for epoch in range(1, args.epochs + 1):
        print(f"epoch {epoch}/{args.epochs}")
        global_step = train_epoch(model, train_loader, loss_fn, optimizer, scheduler, scaler, amp_dtype, device, args.log_every, args.eval_every, history, global_step, validate)
        validate(global_step)

    print(f"best val macro f1: {best_f1:.4f}")




if __name__ == "__main__":
    main()
