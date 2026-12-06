import torch
import torch.nn as nn
from transformers import AutoModel, AutoTokenizer

MODEL_NAME = "bert-base-cased"  # cased so the tokenizer can tell apart things like x and X
NUM_CLASSES = 3  # negative, neutral, positive


def load_tokenizer():
    # same WordPiece tokenizer data_cleaning uses to build [CLS] problem [SEP] context [SEP] step [SEP]
    return AutoTokenizer.from_pretrained(MODEL_NAME)


class StepClassifier(nn.Module):

    def __init__(self, num_classes=NUM_CLASSES, freeze_bert=False):
        super().__init__()
        self.bert = AutoModel.from_pretrained(MODEL_NAME)  # pre-trained 12 layer encoder, fine-tuned end to end
        self.classifier = nn.Linear(self.bert.config.hidden_size, num_classes)
        self.freeze_bert = freeze_bert  # baseline: only train the classification head
        if freeze_bert:
            for p in self.bert.parameters():
                p.requires_grad = False

    def train(self, mode=True):
        super().train(mode)
        if self.freeze_bert:
            self.bert.eval()
        return self

    def forward(self, input_ids, token_type_ids, attention_mask):
        with torch.set_grad_enabled(torch.is_grad_enabled() and not self.freeze_bert):
            outputs = self.bert(input_ids=input_ids, token_type_ids=token_type_ids, attention_mask=attention_mask)
        cls = outputs.last_hidden_state[:, 0]  # final layer representation of the [CLS] token
        return self.classifier(cls)  # logits, softmax is left to the loss (cross entropy) or predict_proba

    def predict_proba(self, input_ids, token_type_ids, attention_mask):
        logits = self.forward(input_ids, token_type_ids, attention_mask)
        return torch.softmax(logits, dim=-1)  # probabilities for negative, neutral, positive
