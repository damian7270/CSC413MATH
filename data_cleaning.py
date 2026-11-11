import json
from collections import Counter, defaultdict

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
            number_diff_rating += 1
            continue
        output.append({
            "problem": problem,
            "context": list(context),
            "step": step,
            "rating": counts[0][0] + 1  # add 1 because ratings need to start from 0 instead of -1 for classification 
        })
    print(f"got rid of {number_diff_rating} duplicates with different ratings and {len(examples) - len(output)} duplicates with same rating")
    return output




def main():
    solutions = load_jsonl("phase1_test.jsonl")
    examples = []
    print(len(solutions), "solutions")
    for solution in solutions:
        examples.extend(solution_to_example(solution))
    print(len(examples), "examples")
    examples = remove_duplicates(examples)
    print(len(examples), " examples after remvoving dupes")
    print(examples[0])



if __name__ == "__main__":
    main()