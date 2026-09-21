from __future__ import annotations

from .fine_tuning_workbench import TrainingExample, audit_dataset, lora_config, promotion_decision as fine_tune_promotion

from .project_runtime import run_with_evidence

def demo():
    audit = audit_dataset([TrainingExample('Summarize incident', 'Root cause and evidence', 'train'), TrainingExample('Classify risk', 'high', 'eval')])
    return {'audit': audit.to_dict(), 'lora': lora_config(8, 16), 'promotion': fine_tune_promotion(0.72, 0.77, 0.98)}

def main() -> None:
    import json
    payload = run_with_evidence('fine-tuning', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
