# Packaging validation

The package was validated on Linux with Python 3.12.14, Pandas 2.2.3 and
scikit-learn 1.8.0. `tested_runtime.json` records these versions. Requirements are
compatibility ranges, not a claim that every version in those ranges was tested.
A clean pip installation on Windows has not been performed here.

Completed checks:

- 32 executable regression tests passed, including fake-client contract tests.
- Original SQLite and CSV match in all three comparison fields; 99,441 unique,
  non-missing original order IDs were verified.
- Seven complete comparisons match independent Pandas/CSV reference facts.
- Scenario 7 refuses unknown filter context, even when claimed evidence is present.
- All seven complete cases retrieve the required rules and render the expected
  four sections with valid mapped citations and fewer than 250 whitespace words.
- Source-code/data fingerprints are unchanged across evaluation.
- Database/CSV, original data tools, retriever and knowledge files retain the
  uploaded originals' bytes. The old answer module is replaced in this separate
  package; the original uploaded project is untouched.
- The notebook's default cells execute without an API call; its paid cell is off.
- Setup and offline evaluation were repeated from a clean extracted package copy.

**Live OpenAI requests performed during this work: zero.** Model tests use a fake
client, so they validate our request/validation/repair control flow, not current
service availability, model compliance, billing or SDK installation. The optional
live path needs the user's environment and key. It is explicitly enabled with
`py evaluate.py --generate` and records success/failure separately.

Final prose is controlled rendering, not an unedited model answer. This removes
unbounded model prose from published output, but does not certify source truth,
arbitrary report settings or all possible investigations. Missing knowledge,
unsupported combinations and conflicting evidence can prevent an answer.

No GitHub changes or messages to teammates were sent. Agent/UI integration and
another member's environment remain pending. Historical records are retained as
history and are not evidence that this final version passed live model testing.
