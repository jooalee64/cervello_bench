# Task 4 answer keys

Status: `pending_human_review`. These keys explain the defect in the introducing change. They are not Hooman-approved.

Each case is the buggy introducing commit, with `pre/` at the parent and `change/` as the overlay under review.

## numpy-broadcast-arrays-none-001

1. **Bug:** `broadcast_arrays()` passes raw arguments to `np.nditer`. `None` means “allocate an output”, so `np.broadcast_arrays(arr, None)` returns uninitialized writeable memory.
2. **Where:** `numpy/lib/_stride_tricks_impl.py` lines 642–645.
3. **Why real:** NumPy #32823 and #32854/#32861 record that matplotlib `bar`/`hist` broke because `hatch=None` went through this path. The change was later reverted.
4. **Reviewer should report:** Convert inputs with `np.asarray` before `nditer`, matching the old behavior and the >64-argument fallback.
5. **Actionable:** This is a runtime correctness bug with a public reproducer, not a style issue.

## click-fish-completion-newline-001

1. **Bug:** Fish completion switched to newline-separated fields and an unquoted `\n` split. Fish completion broke.
2. **Where:** `src/click/shell_completion.py` line 183 and lines 433–436.
3. **Why real:** Issue #3502 says commit `19fd4d6` broke fish completion. PR #3504 reverted that protocol.
4. **Reviewer should report:** Keep the fish complete contract: newline-separated items, optional tab + description. Escape help text; do not emit raw newlines as field separators.
5. **Actionable:** Shell completion fails for real CLIs.

## pydantic-json-schemas-override-001

1. **Bug:** `TypeAdapter.json_schemas()` calls private `_generate_definitions()`, so a subclass override of `generate_definitions()` is skipped.
2. **Where:** `pydantic/type_adapter.py` line 768.
3. **Why real:** Issue #13950 shows the override is ignored on 2.14.0. PR #13951 reverted #13890.
4. **Reviewer should report:** Keep calling the public `generate_definitions()` method, or otherwise preserve subclass overrides.
5. **Actionable:** Silent API break for custom schema generators.

## pydantic-failfast-hashable-001

1. **Bug:** Mutable `FailFast` became hashable. Changing `fail_fast` changes `hash()`.
2. **Where:** `pydantic/types.py` lines 3301–3302.
3. **Why real:** The revert comment on #13503 shows `hash(f)` changing from 1 to 0 after mutation. PR #13536 reverted the change.
4. **Reviewer should report:** Do not add `__hash__` to a mutable object, or make the object immutable first.
5. **Actionable:** Broken dict/set invariants.

## pandas-index-unhashable-001

1. **Bug:** `Index` construction now rejects unhashable elements. Existing code such as `idx.str.split().str.get(0)` builds an Index of lists and raises.
2. **Where:** `pandas/core/indexes/base.py` lines 580–582.
3. **Why real:** Maintainers reverted #64798 in #65697 to keep that existing usage working while the API discussion continued.
4. **Reviewer should report:** The unconditional constructor check is a compatibility break for object-dtype Indexes that currently hold lists.
5. **Actionable:** Downstream nightly failures and a documented revert.

## pandas-nullable-setitem-raise-001

1. **Bug:** Out-of-range nullable integer writes now raise immediately. The shared validator also covers `fillna`/`where`/`mask`.
2. **Where:** `pandas/core/arrays/masked.py` lines 425–435.
3. **Why real:** Review on #68943 asked for a deprecation rather than an immediate raise. The PR author agreed and #68971 reverted it.
4. **Reviewer should report:** Raising on previously accepted fill/set paths needs a deprecation cycle, or the raise must be limited to the silent-wrap setitem bug.
5. **Actionable:** Behavior change on public Index/Series methods.

## pandas-iobase-binary-mode-001

1. **Bug:** `_is_binary_mode()` treats any `IOBase` without `mode` as binary. Self-closing urllib3 streams then get wrapped and later reads raise `I/O operation on closed file`.
2. **Where:** `pandas/io/common.py` lines 1266–1269.
3. **Why real:** PR #71883 documents that #66914 caused `pd.read_json(requests.get(..., stream=True).raw)` to fail on 3.1.
4. **Reviewer should report:** `IOBase` is too broad. urllib3/requests raw responses close at EOF and must not be treated like ordinary binary buffers without handling `closed`.
5. **Actionable:** Public IO regression with a short reproducer.

## sqlalchemy-fairy-finalize-signature-001

1. **Bug:** `_finalize_fairy()`’s signature changed. Remaining callers that still pass the old weakref argument raise `TypeError: _finalize_fairy() got multiple values for argument 'transaction_was_reset'`.
2. **Where:** `lib/sqlalchemy/pool/base.py` lines 1229–1237.
3. **Why real:** The same-day revert commit records that GitHub Actions failed with that TypeError when C extensions were built.
4. **Reviewer should report:** Update every `_finalize_fairy` call site, including tests, to the new signature before landing the finalizer change.
5. **Actionable:** CI crash, not a style nit.

## sqlalchemy-fairy-ref-callback-001

1. **Bug:** `fairy_ref = weakref.ref(fairy)` has no callback. On Python 3.15, callback-less weakrefs in a cycle are cleared only after finalizers run, so the fairy finalizer thinks the fairy is still alive and never returns the connection.
2. **Where:** `lib/sqlalchemy/pool/base.py` lines 723–725.
3. **Why real:** Issue #13738 and fix `a0818447` document permanent pool-slot loss on CPython 3.15.
4. **Reviewer should report:** Give `fairy_ref` a callback, or otherwise make `needs_gc` observe a completed finalizer.
5. **Actionable:** Pool exhaustion after GC of cyclic connections.

## pytest-approx-jax-flat-001

1. **Bug:** `_contains_decimal()` reads `.flat` on sequence-like values. JAX arrays expose `.flat` but raise `NotImplementedError`.
2. **Where:** `src/_pytest/approx.py` lines 1033–1037.
3. **Why real:** Issue #15284 shows `pytest.approx` breaking for JAX arrays in 9.2.0. PR #15285 catches that error.
4. **Reviewer should report:** Do not assume `.flat` is a safe iteration fallback; catch `NotImplementedError` or check the type first.
5. **Actionable:** `pytest.approx` crashes on a supported array type.

## django-sqlite-uri-mkdir-001

1. **Bug:** SQLite connection setup creates parent directories for every non-memory name, including URI names such as `file:...?mode=memory`.
2. **Where:** `django/db/backends/sqlite3/base.py` lines 206–210.
3. **Why real:** Later commit `53155300` says this was a regression in `2f7f30c3` and skips URI names.
4. **Reviewer should report:** Detect `file:` URIs and do not treat them as filesystem paths.
5. **Actionable:** Wrong filesystem writes for documented SQLite URI databases.

## django-yaml-sort-keys-001

1. **Bug:** `yaml.dump(..., sort_keys=False, **self.options)` crashes if the caller also passes `sort_keys`.
2. **Where:** `django/core/serializers/pyyaml.py` lines 59–64.
3. **Why real:** Later commit `a269574f` records the crash and switches to `setdefault`.
4. **Reviewer should report:** Put the default in `self.options` instead of passing `sort_keys` twice.
5. **Actionable:** Serializer crash on a documented option.

## django-non-atomic-async-001

1. **Bug:** `@non_atomic_requests` always wraps the view in a sync function, so async views are no longer coroutine functions.
2. **Where:** `django/db/transaction.py` lines 345–347.
3. **Why real:** Later commit `93d7e82b` records that async views stopped being recognized.
4. **Reviewer should report:** Preserve coroutine-ness with an async wrapper when the view is async.
5. **Actionable:** Decorator breaks async views.

## django-form-media-safestring-001

1. **Bug:** `Media` now converts every `str` js/css entry into `Script`/`Stylesheet`. `SafeString` is a `str` subclass, so `mark_safe("<script ...>")` is treated as a path and percent-encoded.
2. **Where:** `django/forms/widgets.py` lines 154–161.
3. **Why real:** Later commit `99d56e5c` restores the html-safe rendering path and names this regression.
4. **Reviewer should report:** Leave objects with `__html__` un-normalized so complete tags still render verbatim.
5. **Actionable:** Documented media idiom breaks.

## django-unique-together-deferred-sql-001

1. **Bug:** Removing `unique_together` deletes the first deferred SQL statement that matches table and columns, including unrelated deferred SQL.
2. **Where:** `django/db/backends/base/schema.py` lines 671–682.
3. **Why real:** Later commit `f608b240` preserves unrelated deferred SQL and records the regression.
4. **Reviewer should report:** Match the unique constraint itself, for example by index name suffix `_uniq`, not only table and columns.
5. **Actionable:** Migration schema operations can drop required SQL.

## django-formset-sliced-ordering-001

1. **Bug:** Model formsets call `order_by()` on every queryset that is not totally ordered, including sliced querysets.
2. **Where:** `django/forms/models.py` lines 779–781.
3. **Why real:** Later commit `f0e7bd90` skips sliced querysets and records the regression.
4. **Reviewer should report:** Do not reorder a sliced queryset; slicing and `order_by()` do not compose safely.
5. **Actionable:** Formset queryset ordering breaks for sliced inputs.

## django-geojson-recursion-001

1. **Bug:** The new GeoJSON preparser calls `json.loads()` with no `RecursionError` handler. Deep nesting raises `RecursionError` instead of `ValueError`.
2. **Where:** `django/contrib/gis/gdal/geojson.py` lines 44–45.
3. **Why real:** Later commit `d3954c98` reraises `RecursionError` as `ValueError` so form fields can raise `ValidationError`.
4. **Reviewer should report:** Catch `RecursionError` from `json.loads()` and convert it to the documented parse error.
5. **Actionable:** Uncaught interpreter error on hostile or accidental deep GeoJSON.

## django-accept-header-parse-001

1. **Bug:** `parse_header_parameters()` now raises `ValueError` for unparsable parameters. Accept-header parsing does not catch that error.
2. **Where:** `django/utils/http.py` lines 367–375.
3. **Why real:** Later commit `c896b3e5` ignores unparsable media ranges because `HttpRequest.accepts()` crashed.
4. **Reviewer should report:** Either keep the old tolerant parse for request headers, or catch `ValueError` at the Accept-header call sites.
5. **Actionable:** Client-supplied headers can cause a server error.

## django-boolean-null-negation-001

1. **Bug:** Conditional expressions on backends without a native boolean field are no longer accepted directly in WHERE. Negating a nullable boolean then compiles through a CASE that maps NULL to 0.
2. **Where:** `django/db/backends/base/operations.py` lines 726–739.
3. **Why real:** Later commit `84bc44fe` preserves NULL when negating nullable boolean expressions and names this regression.
4. **Reviewer should report:** The new WHERE support check changes NULL semantics for negated boolean expressions on SQLite/MySQL/Oracle.
5. **Actionable:** Query results change for NULL booleans.

## django-admin-deferred-select-related-001

1. **Bug:** When `list_select_related` is False, the changelist now `select_related()`s related `list_display` fields, including deferred foreign keys.
2. **Where:** `django/contrib/admin/views/main.py` lines 531–533.
3. **Why real:** Later commit `8afdd2bd` skips deferred foreign keys and records the regression.
4. **Reviewer should report:** Honor the queryset select mask / deferred fields when adding automatic joins.
5. **Actionable:** `defer()` on the changelist queryset is ignored.
