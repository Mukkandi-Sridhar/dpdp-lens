# Roadmap

| Status | Work |
|---|---|
| Done | Checklist of 23 requirements, with all 28 legal references compared with the Gazette text |
| Done | 149 apps listed, 121 policies collected, 115 distinct |
| Done | Audit pipeline with quote, topic and scope checks |
| Done | Tests of the proof check (true and false quotes) and of the search step |
| Done | Trial audit of 10 policies, method frozen (`data/frozen_method.txt`), audit of all 115 |
| Done | Web page on your own computer (`dpdp-lens web`) and a [simple version](../simple_version/README.md) |
| Done | Baselines B0 (keyword rules) and B2 (no checks) run on the 40 test policies; label checker; one command for the final results |
| Done | Quick check without AI; PDF policies; clear messages for pages that cannot be read |
| Next | Label 5 pilot policies and correct the [labelling guide](ANNOTATION_GUIDE.md) |
| Next | Label 40 test policies without seeing the tool's answers |
| Next | Accuracy, false compliance rate and agreement with human labels |
| Next | Run baseline B1 (plain LLM), then compare all systems with the labels |
| Planned | Repeat runs to measure how stable the answers are |
| Planned | Review of the checklist by a lawyer |
| Ideas | Hindi and Telugu policies; open-weight models; a new audit after May 2027 |

## Risks

| Risk | Plan |
|---|---|
| The checklist reads the law wrongly | Legal review; call the output a readiness check |
| Only one annotator | Label a random part twice and report the agreement openly |
| Tuning on the test set | The method was frozen before labelling |
| API cost | Saved answers, a small model and a spending limit in the program |
