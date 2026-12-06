import json
from collections import Counter, defaultdict
import random
import torch
import argparse

MAX_LEN = 512
val_proportion = 0.1

def load_jsonl(file_path):
    data = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            data.append(json.loads(line))
    return data


def solution_to_example(solution):
    labels = solution.get("label") or {}

    if labels.get("finish_reason") == "bad_problem":
        return []
    
    steps = labels.get("steps") or []
    problem = solution["question"]["problem"]

    context, examples = [], []

    for step in steps:
        completions = step.get("completions") or []

        for completion in completions:
            r = completion.get("rating")

            step_text = completion.get("text")
            if r is None or not step_text:
                continue
            examples.append({
                "problem": problem,
                "context": list(context),
                "step": step_text,
                "rating": r
            })

        chosen_completion = step.get("chosen_completion")
        if chosen_completion is not None and completions:
            context.append(completions[chosen_completion].get("text"))
        elif step.get("human_completion") and step["human_completion"].get("text"):
            context.append(step["human_completion"]["text"])
        else:
            break

    return examples
        

def remove_duplicates(examples):
    grouped = defaultdict(list)
    for example in examples:
        key = (example["problem"], tuple(example["context"]), example["step"])
        grouped[key].append(example["rating"])

    output, number_diff_rating = [], 0
    for (problem, context, step), ratings in grouped.items():
        counts = Counter(ratings).most_common()
        if len(counts) != 1 and counts[0][1] == counts[1][1]:
            number_diff_rating += len(ratings)
            continue
        output.append({
            "problem": problem,
            "context": list(context),
            "step": step,
            "rating": counts[0][0] + 1  # add 1 because ratings need to start from 0 instead of -1 for classification bert
        })
    print(f"got rid of {number_diff_rating} duplicates with different ratings and {len(examples) - len(output) - number_diff_rating} duplicates with same rating")
    return output


problem_ids = {}

def add_problem_id(problem):
    if problem not in problem_ids:
        problem_ids[problem] = len(problem_ids)
    return problem_ids[problem]

def clean_file(path):
    solutions = load_jsonl(path)
    examples = []
    for solution in solutions:
        examples.extend(solution_to_example(solution))
    examples = remove_duplicates(examples)
    for example in examples:
        example["problem_id"] = add_problem_id(example["problem"])
    return examples

def split_by_problem(examples, proportion=val_proportion, seed=67):
    problem_ids = list(set(example["problem_id"] for example in examples))
    random.seed(seed)
    random.shuffle(problem_ids)
    val_problem_ids = set(problem_ids[:int(len(problem_ids) * proportion)])
    train_set, val_set = [], []
    for example in examples:
        if example["problem_id"] in val_problem_ids:
            val_set.append(example)
        else:
            train_set.append(example)
    return train_set, val_set


def tokenize_example(examples, tokenizer):

    cache = {}

    def ids(text):
        if text not in cache:
            cache[text] = tokenizer.encode(text, add_special_tokens=False)
        return cache[text]

    cls_id = tokenizer.cls_token_id
    sep_id = tokenizer.sep_token_id

    # filled in as we go instead of keeping python lists, and in small dtypes to save memory (train.py converts back to long per batch)
    assert tokenizer.vocab_size <= torch.iinfo(torch.int16).max, "vocab does not fit in int16"
    n = len(examples)
    inp_ids = torch.zeros(n, MAX_LEN, dtype=torch.int16)
    token_type_ids = torch.zeros(n, MAX_LEN, dtype=torch.int8)
    attention_mask = torch.zeros(n, MAX_LEN, dtype=torch.int8)
    labels = torch.zeros(n, dtype=torch.long)
    lengths = 0

    number_truncate = 0

    for i, example in enumerate(examples):
        problem_ids = ids(example["problem"])
        current = ids(example["step"])
        prev = [ids(s) for s in example["context"]]

        max_len = MAX_LEN - 4

        was_truncated = False
        if len(problem_ids) + len(current) > max_len:
            was_truncated = True
            keep_current = min(len(current), max_len // 2)
            problem_ids = problem_ids[:max_len - keep_current]
            current = current[:keep_current]
        used_len = len(problem_ids) + len(current)

        kept, truncated = [], False

        for p in reversed(prev):
            if used_len + len(p) <= max_len:
                kept.append(p)
                used_len += len(p)
            else:
                truncated = True
                break
        kept.reverse()
        if truncated or was_truncated:
            number_truncate += 1


        cntx = [t for p in kept for t in p]

        sequence = [cls_id] + problem_ids + [sep_id] + cntx + [sep_id] + current + [sep_id]

        inp_ids[i, :len(sequence)] = torch.tensor(sequence, dtype=torch.int16)
        token_type_ids[i, len(problem_ids) + 2:len(sequence)] = 1  # 0 for [CLS] problem [SEP], 1 for context [SEP] step [SEP]
        attention_mask[i, :len(sequence)] = 1
        labels[i] = example["rating"]
        lengths = max(lengths, len(sequence))

    print(f"tokenized {len(examples)} examples, truncated {number_truncate} examples")

    # padding is already done, cut down to the longest example (clone so torch.save does not save the whole MAX_LEN tensor)
    return {

        "input_ids": inp_ids[:, :lengths].clone(),
        "token_type_ids": token_type_ids[:, :lengths].clone(),
        "attention_mask": attention_mask[:, :lengths].clone(),
        "labels": labels
    }

def write_jsonl(examples, path):
    with open(path, "w", encoding="utf-8") as f:
        for example in examples:
            f.write(json.dumps(example) + "\n")

def count_ratings(examples):
    counts = Counter(example["rating"] for example in examples)
    print("ratings counts:", counts)
    return counts

def calc_class_weights(counts):
    tot = sum(counts.values())
    return {label: tot / (count * len(counts)) for label, count in counts.items()}



def main():
    """ to run do: python data_cleaning.py --train_input <path_to_train_input> --test_input <path_to_test_input> --output_train <path_to_output_train> --output_val <path_to_output_val> --output_test <path_to_output_test> --tokenize (if you want to tokenize the data)"""
    # WARNING: tokenizing the data requires a lot of memory and might crash if you dont have enough RAM (10GB+).
    parser = argparse.ArgumentParser()
    parser.add_argument("--train_input", type=str, required=True) # the path of the input train file is
    parser.add_argument("--test_input", type=str, required=True) # the path of the input test file is
    parser.add_argument("--output_train", type=str, required=True) # name of the output train file
    parser.add_argument("--output_val", type=str, required=True) # name of the output validation file
    parser.add_argument("--output_test", type=str, required=True) # name of the output test file
    parser.add_argument("--output_weights", type=str, default="class_weights.json") # name of the output file for class weights
    parser.add_argument("--tokenize", action="store_true") # whether to tokenize the data or not
    args = parser.parse_args()

    
    train_val_set = clean_file(args.train_input)
    test_set = clean_file(args.test_input)

    
    train_set, val_set = split_by_problem(train_val_set)

    def pids(examples):
        return {e["problem_id"] for e in examples}
    assert not (pids(train_set) & pids(val_set)), "same problem in train/val"
    assert not (pids(train_set) & pids(test_set)), "same problem in train/test"
    assert not (pids(val_set) & pids(test_set)), "same problem in val/test"


    print("train:", len(train_set), "val:", len(val_set), "test:", len(test_set))
    print("val ratings:", count_ratings(val_set))
    print("test ratings:", count_ratings(test_set))


    counts = count_ratings(train_set)
    weights = calc_class_weights(counts)
    weights = [weights.get(0, 0.0), weights.get(1, 0.0), weights.get(2, 0.0)]  # 0.0 if a class is missing from train
    with open(args.output_weights, "w") as f:
        json.dump(weights, f)   # negative, neutral, positive
    print("class weights (negative, neutral, positive):", weights)


    write_jsonl(train_set, args.output_train)
    write_jsonl(val_set, args.output_val)
    write_jsonl(test_set, args.output_test)

    if args.tokenize:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained("bert-base-cased")
        for name, split in [("train", train_set), ("val", val_set), ("test", test_set)]:
            tokenized = tokenize_example(split, tokenizer)
            torch.save(tokenized, f"{name}_tokenized.pt")




if __name__ == "__main__":
    main()