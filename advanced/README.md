# Advanced offline NER experiment
This separate CLI is not connected to the browser or export workflow. It requires a reviewed local Hugging Face-compatible token classification model with safetensors, PyTorch and Transformers. Candidate: an XLM-R-based multilingual NER model; Swahili performance and model licensing must be independently checked. No specific model is approved or bundled.
Provision dependencies in a dedicated environment on a trusted connected machine, review and pin versions and hashes, then transfer offline. Obtain a trusted SHA-256 manifest mapping every relative model file path to its digest; do not treat a self-generated manifest as proof of provenance.
Run with networking disabled:
python advanced/local_ner.py --model /path/to/model --manifest /path/to/trusted-manifest.json --input advanced/fixtures.jsonl
The CLI refuses mismatched model files, remote code, non-synthetic fixtures and overlength inputs. Environment flags are not an OS network sandbox. Output offsets are Python Unicode code-point offsets, not JavaScript UTF-16 offsets. Do not merge into browser findings without conversion and regression tests.
No model execution or accuracy is claimed until actual results are recorded. Do not use real testimony.
