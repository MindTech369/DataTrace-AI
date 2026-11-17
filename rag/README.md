# RAG Module

Retrieves KPI definitions, data dictionary entries, and
investigation rules to support evidence-based explanations
of differences between reports.

## Files

- retrieval.py: Retrieves relevant documentation using
  TF-IDF and cosine similarity.
- rag_answer.py: Generates explanations from supplied
  report settings, computed evidence, and references.
- knowledge_base/: Stores the project documentation.

## Workflow

1. SQL tools calculate the evidence.
2. The retriever selects relevant documentation and
   includes the required KPI definition.
3. The language model explains the supplied results.
4. The code checks the citation IDs in the response.

The language model does not execute SQL itself.
Tool selection is not automated by this module.

## Local evaluation

Four controlled cases were evaluated:

- Status filters: 7,269 versus 7,069 orders.
- Date boundaries: 7,069 versus 6,818 orders.
- Synthetic duplicates: 7,079 rows versus 7,069 unique orders.
- Missing information: The model should state that the
  cause cannot be determined from the supplied information.

## Limitations

- Results cover the evaluated cases, not every possible question.
- Citation ID validation does not verify that every claim
  is supported by its source.
- Recorded delivered status does not establish delivery
  by the reporting-period end.
- Synthetic duplicate data is for testing only.

## Integration status

Knowledge retrieval and RAG module import passed on a
downloaded copy of the team repository.

The example successfully assembled SQL evidence and references.
Paid answer generation was tested previously in the standalone
project and was not repeated after reorganizing the files.

Agent and interface integration testing remains pending.
