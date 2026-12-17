# Hooman review checklist

All 20 cases are **`pending_human_review`**. None are marked Hooman-approved.

For each case directory under `reports/task4_python_review/cases/`:

- [ ] Confirm the GitHub commit URL opens and matches `provenance.json`.
- [ ] Confirm the commit date is after 2026-03-31.
- [ ] Confirm `pre/` is the parent tree of the changed files and `change/` is the introducing commit overlay.
- [ ] Confirm the truth lines point at the defect in the post-change file, not at the later fix.
- [ ] Confirm the answer key describes the underlying bug, not only the later patch.
- [ ] Confirm the finding is reviewable from the changed code and surrounding files in the case.
- [ ] Confirm the case is a real public change, not a synthetic bug.
- [ ] Mark approved or rejected only after that review.

## Case list

- [ ] numpy-broadcast-arrays-none-001
- [ ] click-fish-completion-newline-001
- [ ] pydantic-json-schemas-override-001
- [ ] pydantic-failfast-hashable-001
- [ ] pandas-index-unhashable-001
- [ ] pandas-nullable-setitem-raise-001
- [ ] pandas-iobase-binary-mode-001
- [ ] sqlalchemy-fairy-finalize-signature-001
- [ ] sqlalchemy-fairy-ref-callback-001
- [ ] pytest-approx-jax-flat-001
- [ ] django-sqlite-uri-mkdir-001
- [ ] django-yaml-sort-keys-001
- [ ] django-non-atomic-async-001
- [ ] django-form-media-safestring-001
- [ ] django-unique-together-deferred-sql-001
- [ ] django-formset-sliced-ordering-001
- [ ] django-geojson-recursion-001
- [ ] django-accept-header-parse-001
- [ ] django-boolean-null-negation-001
- [ ] django-admin-deferred-select-related-001
