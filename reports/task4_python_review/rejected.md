# Rejected and uncertain candidates

These were inspected and not included. No replacement cases were invented.

## Rejected

| Candidate | Reason |
| --- | --- |
| Django introducing commits dated on or before 2026-03-31 | Fail the confirmed cutoff. Examples: `8db593de` 2024-02-14, `087bb9e8` 2026-02-06, `1a8fd5cf` 2026-03-12, `4b2b4bf0` 2026-03-18. |
| aiohttp / urllib3 / black CI or pre-commit reverts | No Python review defect. |
| Click deprecation reverts (`e2bddbc8`, `fbdd4340`) | Deprecation-policy reversals, not reviewable runtime defects. |
| pandas urllib3 revert `#71981` | PR body says the revert was only because the whatsnew note landed in 3.1.1 instead of 3.1.2. |
| pydantic docs revert `#13607` | Documentation only. |
| SQLAlchemy `Session.binds` revert | Revert reason is additional review comments, with no recorded runtime defect. |
| SQLAlchemy collation quoting revert | Revert reason is incomplete design scope, not a demonstrated bug in the change. |
| SQLAlchemy `df43163a` filter_by change | Commit is not on `main`. The landed fix is `c6b4ee65`; the named earlier cause `#8601` is from 2022. |
| NumPy ruff E501 revert | Lint-only. |
| Django `2314cdf1` SQLite compound ORDER BY | Later “mostly reverts” commit does not state a defect. |
| Django oracledb `cf63ff21` | Real later revert, held back because 20 stronger mixed-repo cases were already available. |

## Uncertain / not used

| Candidate | Reason |
| --- | --- |
| pytest NodeId `431f3e1f` | Later crash depends on CPython 3.10.0 slotted-dataclass bug `#88815`. A reviewer would need that interpreter detail. |
| NumPy finfo aliasing `#32947` | Public issue is real, but the post-cutoff introducing commit that made the old Windows aliasing harmful was not uniquely pinned. |
| Django KEEP backups not selected | `1a9fba7a` verbatim spaces, `0804aed3` multiline tags, `5d911f2d` double-dot literals, `a2348c85` pk `db_default`. These remain unused backups, not rejected for missing evidence. |
| pandas `#62523` / `#64807` later regression fixes | Introducing commits are 2026-02-20 and 2026-03-25, both on or before the cutoff. |

## Selected set composition

20 validated cases from 7 public Python repositories. Django is 10 of 20 because those introducing commits have explicit later “Regression in SHA” evidence. The other 10 come from NumPy, Click, Pydantic, pandas, SQLAlchemy, and pytest.
