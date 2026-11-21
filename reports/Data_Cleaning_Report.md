# SupportIQ — Data Cleaning & Preprocessing Report

## Person 2 Deliverable

### Scope

Prepared the English-only ticket dataset for handoff to the machine-learning stage. Work is limited to data cleaning, text normalization, validation, and reusable preprocessing. No train/test split, vectorization, model training, or model evaluation is included.

### Dataset snapshot

- English working dataset reviewed: **16,338 rows and 16 source columns**.
- Selected handoff fields: `subject`, `body`, `type`, `queue`, `priority`.
- Derived field: `text` (cleaned subject + body).
- Final shape of `cleaned_dataset.csv`: **16,326 rows × 6 columns** (16,338 cleaned rows minus 12 rows with duplicate or conflicting bodies, see "Duplicate bodies and label consistency").

### Initial quality findings

- Missing `subject`: **2,607 (15.96%)**. Retained as empty string because `body` is available; tickets were not dropped.
- Missing `body`: **0**.
- Missing target values (`type`, `queue`, `priority`): **0**.
- Exact duplicate rows: **0**.
- Duplicate cleaned subject + body (`text`): **0**.
- Duplicate cleaned `body` values: **8 bodies appear twice** with different subjects (16 rows). In 4 of the 8 groups the labels disagree (type differs in 3 groups, queue in 2, priority in 3). See "Duplicate bodies and label consistency" below.
- `answer`, `language`, `version`, and `tag_1`–`tag_8` were excluded from the selected modeling handoff table; original source remains unchanged.

### Target labels observed (before removing duplicate bodies)

- `type`: Incident 6,571 (40.22%); Request 4,665 (28.55%); Problem 3,397 (20.79%); Change 1,705 (10.44%).
- `priority`: medium 6,618 (40.51%); high 6,346 (38.84%); low 3,374 (20.65%).
- `queue`: Technical Support 4,737; Product Support 3,073; Customer Service 2,410; IT Support 1,942; Billing and Payments 1,595; Returns and Exchanges 820; Service Outages and Maintenance 664; Sales and Pre-Sales 513; Human Resources 348; General Inquiry 236.

### Cleaning operations

1. Selected the five agreed fields.
2. Filled missing subject values with an empty string instead of deleting records.
3. Trimmed leading/trailing whitespace in text and target columns.
4. Decoded HTML entities.
5. Converted literal escaped newline, carriage-return, and tab sequences into spaces.
6. Removed HTML line-break tags and remaining HTML tags.
7. Removed known anonymization placeholders and known email/name signature templates, including the malformed trailing `[your` case.
8. Normalized repeated whitespace and lowercased all text (intentional: every text column is lowercase, so use uncased models/tokenizers).
9. Preserved Unicode characters (including German umlauts) and retained meaningful technical terms.
10. Created a combined `text` field while retaining `subject` and `body`.

### Text statistics recorded from the notebook run (before removing duplicate bodies)

- Combined text count: 16,338.
- Mean length: 404.59 characters.
- Standard deviation: 178.83.
- Minimum: 18.
- Median: 416.
- 75th percentile: 564.
- Maximum: 1,174.
- Empty combined texts: 0.

### Quality-control status

- The earlier malformed trailing `[your` case is fixed: no body in `cleaned_dataset.csv` ends with `[your`, and no unclosed `[your` remains.
- **8 rows still contain template placeholders in square brackets**: `[customer name]` (2), `[date]` (2), `[your company]`, `[current platform]`, `[tel number]` and `[tel_num]` (1 each). Another 3 rows contain "dear ," where a name was removed. These are 0.05% of the data, are kept as they are, and are not expected to affect model training. The validation cell only looks for `[name]`, `[your name]`, `[email]` and `[your email]`, so it does not count these; the notebook lists them in section 7.
- The duplicate check in the notebook had a regex typo (`\\s+` instead of `\s+`); it is fixed. Re-run the notebook to refresh that output.

### Duplicate bodies and label consistency

- 8 `body` values appear twice with different subjects (16 rows). In 4 of the 8 groups the labels disagree (type differs in 3 groups, queue in 2, priority in 3). Example: the body "assistance required" is labelled Incident / Product Support / low in one ticket and Change / Billing and Payments / high in another. This is evidence of label noise.
- **Decision (applied in notebook section 9.2):**
  - Same labels in all rows of the group (4 groups): keep the first row, drop the repeat (4 rows dropped).
  - Different labels (4 groups): drop all rows of that body, because there is no way to know which label is right (8 rows dropped).
  - **12 rows (0.07%) are removed in total.** No label was modified.
- `cleaned_dataset.csv` is the **only dataset file** and already has those 12 rows removed (16,326 rows). `duplicate_body_review.csv` is documentation only: it lists the 16 affected rows with the action taken for each (`row_id` is the row position before removal).
- Only **identical** bodies were handled. Similar but not identical texts (for example the same sentence with and without a final period) are still in the data; if model scores look unusually high, check the similarity between train and test.

### Target labels and text length in the final `cleaned_dataset.csv`

- `type`: Incident 6,565; Request 4,661; Problem 3,397; Change 1,703.
- `priority`: medium 6,614; high 6,340; low 3,372.
- `queue`: Technical Support 4,736; Product Support 3,066; Customer Service 2,408; IT Support 1,942; Billing and Payments 1,594; Returns and Exchanges 819; Service Outages and Maintenance 664; Sales and Pre-Sales 513; Human Resources 348; General Inquiry 236.
- Text length (combined text): mean 404.84, std 178.66, min 18, median 416.5, max 1,174.

### Notes for the ML stage

- `cleaned_dataset.csv` is the single input file of the ML stage.
- Read the CSV with `pd.read_csv("cleaned_dataset.csv", keep_default_na=False)`; otherwise the 2,607 empty subjects load as NaN. `text` is not affected.
- All text is lowercase, so use uncased models/tokenizers.

### Handoff files

- `notebooks/0_2_Cleaning_Preprocessing.ipynb`
- `src/text_preprocessor.py`
- `documentation/data_dictionary.csv`
- `documentation/Data_Cleaning_Report.md`
- `documentation/duplicate_body_review.csv`
- `data/processed/cleaned_dataset.csv` (created when the notebook is run)

### Out of scope for Person 2

- Train/test split.
- TF-IDF or embeddings.
- Model-specific tokenization/stopword removal/lemmatization.
- Model training, hyperparameter tuning, evaluation, or sentiment model sourcing.

### Short Text Analysis

A total of 29 tickets were identified with combined text lengths below 50 characters.

After manually reviewing these records, all tickets were retained because their content was either understandable, meaningful, or represented short customer inquiries.

No records were removed based solely on text length. One of them was removed with the duplicate bodies, so 28 remain in the final file; 21 of the 28 have no subject. Monitor them in the error analysis of the ML stage.

Some tickets contained generic expressions such as "assistance needed" or "hello support team". These were retained to avoid unnecessary data loss.

Exact duplicate bodies with conflicting labels are listed in `documentation/duplicate_body_review.csv`. Original target labels were preserved without manual modification.
