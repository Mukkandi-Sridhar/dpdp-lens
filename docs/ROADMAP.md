# Roadmap

| Status | Work |
|---|---|
| Done | Checklist of 23 requirements, with all 28 legal references compared with the Gazette text |
| Done | 149 apps listed, 121 policies collected, 115 distinct |
| Done | Audit pipeline with quote, topic and scope checks |
| Done | Tests of the proof check (true and false quotes) and of the search step |
| Done | Trial audit of 10 policies, method frozen (`data/frozen_method.txt`), audit of all 115 |
| Next | Label 5 pilot policies and correct the [labelling guide](ANNOTATION_GUIDE.md) |
| Next | Label 40 test policies without seeing the tool's answers |
| Next | Accuracy, false compliance rate and agreement with human labels |
| Next | Comparison with keyword rules, a plain LLM and the pipeline without checks |
| Planned | Repeat runs to measure how stable the answers are |
| Planned | Web page: paste a link, see the report card |
| Planned | Review of the checklist by a lawyer |
| Ideas | PDF policies; Hindi and Telugu policies; open-weight models; a new audit after May 2027 |

## Risks

| Risk | Plan |
|---|---|
| The checklist reads the law wrongly | Legal review; call the output a readiness check |
| Only one annotator | Label a random part twice and report the agreement openly |
| Tuning on the test set | The method was frozen before labelling |
| API cost | Saved answers, a small model and a spending limit in the program |
