from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import json


@dataclass(frozen=True)
class PEFTTrainingPlan:
    model_name: str
    train_file: str
    output_dir: str
    rank: int = 16
    alpha: int = 32
    dropout: float = 0.05
    learning_rate: float = 2e-4
    epochs: float = 1.0
    batch_size: int = 1
    gradient_accumulation_steps: int = 8
    max_seq_length: int = 2048

    def to_dict(self) -> dict:
        return asdict(self)

    def validate(self) -> None:
        if self.rank <= 0 or self.alpha <= 0:
            raise ValueError("LoRA rank/alpha must be positive")
        if not (0 <= self.dropout < 1):
            raise ValueError("LoRA dropout must be in [0,1)")
        if self.learning_rate <= 0 or self.epochs <= 0 or self.batch_size <= 0:
            raise ValueError("training hyperparameters must be positive")


def write_training_manifest(plan: PEFTTrainingPlan, path: str | Path) -> None:
    plan.validate()
    Path(path).write_text(json.dumps(plan.to_dict(), indent=2, sort_keys=True), encoding="utf-8")


def run_sft(plan: PEFTTrainingPlan):
    """Run PEFT/LoRA supervised fine-tuning with Hugging Face TRL.

    Heavy dependencies and model downloads are intentionally deferred until this
    function is called in a GPU-capable environment.
    """
    plan.validate()
    try:
        from datasets import load_dataset
        from peft import LoraConfig
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install the 'training' optional dependencies to run PEFT/TRL fine-tuning") from exc

    dataset = load_dataset("json", data_files={"train": plan.train_file})["train"]
    tokenizer = AutoTokenizer.from_pretrained(plan.model_name, use_fast=True)
    model = AutoModelForCausalLM.from_pretrained(plan.model_name, device_map="auto")
    peft_config = LoraConfig(
        r=plan.rank,
        lora_alpha=plan.alpha,
        lora_dropout=plan.dropout,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    )
    config = SFTConfig(
        output_dir=plan.output_dir,
        learning_rate=plan.learning_rate,
        num_train_epochs=plan.epochs,
        per_device_train_batch_size=plan.batch_size,
        gradient_accumulation_steps=plan.gradient_accumulation_steps,
        max_seq_length=plan.max_seq_length,
        logging_steps=10,
        save_strategy="epoch",
        report_to="none",
    )
    trainer = SFTTrainer(model=model, args=config, train_dataset=dataset, processing_class=tokenizer, peft_config=peft_config)
    result = trainer.train()
    trainer.save_model(plan.output_dir)
    tokenizer.save_pretrained(plan.output_dir)
    return result
