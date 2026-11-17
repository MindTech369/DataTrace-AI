from pathlib import Path
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KnowledgeRetriever:
    def __init__(self, knowledge_dir="knowledge_base"):
        self.chunks = []

        required_files = [
            "kpi_definition.md",
            "investigation_rules.md",
            "data_dictionary.md"
        ]

        for filename in required_files:
            path = Path(knowledge_dir) / filename
            text = path.read_text(encoding="utf-8").strip()

            if not text:
                raise ValueError(f"Empty knowledge file: {filename}")

            title = text.splitlines()[0].lstrip("# ").strip()
            sections = re.split(r"\n(?=### )", text)

            for number, section in enumerate(sections, start=1):
                section = section.strip()

                # Skip sections containing only a heading.
                has_content = any(
                    line.strip()
                    and not line.strip().startswith("#")
                    and line.strip() != "-"
                    for line in section.splitlines()
                )

                if not has_content:
                    continue

                is_test_data = section.startswith("### Test Data")

                if section.startswith("### "):
                    section = f"{title}\n\n{section}"

                self.chunks.append({
                    "chunk_id": f"{filename}::section_{number}",
                    "source": filename,
                    "text": section,
                    "is_test_data": is_test_data
                })

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2)
        )

        self.vectors = self.vectorizer.fit_transform(
            [chunk["text"] for chunk in self.chunks]
        )

    def retrieve(self, question, top_k=2, include_test_data=False):
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question must be a non-empty string.")

        if type(top_k) is not int or top_k < 1:
            raise ValueError("top_k must be a positive integer.")

        if not isinstance(include_test_data, bool):
            raise ValueError("include_test_data must be True or False.")

        # This prototype supports one KPI.
        context = [
            {**chunk, "retrieval_method": "required_kpi_definition"}
            for chunk in self.chunks
            if chunk["source"] == "kpi_definition.md"
        ]

        question_vector = self.vectorizer.transform([question])
        scores = cosine_similarity(
            question_vector, self.vectors
        ).ravel()

        seen = {item["chunk_id"] for item in context}
        added = 0

        for index in scores.argsort()[::-1]:
            if added >= top_k or scores[index] <= 0:
                break

            chunk = self.chunks[index]

            if chunk["chunk_id"] in seen:
                continue

            if chunk["is_test_data"] and not include_test_data:
                continue

            context.append({
                **chunk,
                "score": float(scores[index]),
                "retrieval_method": "tfidf"
            })

            seen.add(chunk["chunk_id"])
            added += 1

        return context
