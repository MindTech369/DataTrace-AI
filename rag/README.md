# Grounded RAG component

`retrieval.py` is the original TF-IDF/cosine retriever. `knowledge_base/` contains
the original project rules, KPI definition and data dictionary.

`rag_answer.py` computes fresh evidence through `tools.investigation`, verifies
required retrieved rules, and assembles a controlled explanation. The optional
model path validates a JSON contract instead of publishing free-form prose.
`knowledge_manifest.json` protects the mapping between reviewed rules and chunk IDs.

This is a bounded retrieval-grounded explanation component. It does not implement
an agent or SQL tool selection. See `docs/INTEGRATION.md` for the new call contract,
`tests/README.md` for eight-case results, and the root README for execution.

Recorded delivered status does not establish delivery by reporting-period end.
Previous free-form model failures remain in evaluation history.
