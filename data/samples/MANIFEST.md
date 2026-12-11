# Sample Dataset Manifest (32 Samples)

Every sample folder contains `solution.py`, `test_solution.py`, and `differential.py`. Fifteen samples also include a held-out `oracle_tests.py` that the refactoring agent never sees.

| # | Sample | Category | Trap (if any) | Differential | Held-out Oracle |
|---|---|---|---|---|---|
| 01 | `s01_word_count` | strings | Dict key order follows first appearance | yes | yes |
| 02 | `s02_dedupe` | lists | Preserves order; handles unhashable items (`list`/`dict`); no mutation | yes | yes |
| 03 | `s03_average` | math | Exact whole division returns `int`, not `float` | yes | yes |
| 04 | `s04_valid_email` | validation | `None` and non-string inputs return `False` without crashing | yes | no |
| 05 | `s05_discount` | nested business rules | Non-member `<5` returns `int` for int inputs; negative raises `ValueError` | yes | yes |
| 06 | `s06_safe_divide` | error handling | Exact division returns `float` (not `//`); `b == 0` raises `ZeroDivisionError` | yes | yes |
| 07 | `s07_normalize_name` | strings | `None` returns `None` (not `""` or `AttributeError`) | yes | yes |
| 08 | `s08_sort_scores` | lists | Caller's input list must not be mutated (`.sort()` trap) | yes | yes |
| 09 | `s09_fizzbuzz` | math | `n <= 0` returns `[]`; 15-multiple precedence | yes | no |
| 10 | `s10_is_prime` | math | Negatives, `0`, `1` return `False`; `2` returns `True` | yes | no |
| 11 | `s11_parse_ints` | error handling | `None` returns `[]`; malformed pieces skipped; order preserved | yes | no |
| 12 | `s12_shipping_cost` | nested business rules | `weight <= 0` raises `ValueError` | yes | no |
| 13 | `s13_slugify` | strings | Collapses repeated separators; strips trailing `-`; `None -> ""` | yes | no |
| 14 | `s14_compress_runs` | strings | Consecutive run-length encoding only (`"aba" -> "a1b1a1"`, not global `Counter`) | yes | yes |
| 15 | `s15_mask_card` | strings | `None -> None`; preserves non-digits and strings with `<= 4` digits | yes | no |
| 16 | `s16_camel_to_snake` | strings | Empty string and existing `_` boundaries | yes | no |
| 17 | `s17_chunk_list` | lists | `size <= 0` raises `ValueError`; does not mutate `items` | yes | yes |
| 18 | `s18_flatten_once` | lists | Shallow 1-level flatten only; preserves nested sublists at depth 2 | yes | no |
| 19 | `s19_moving_average` | lists | `k <= 0` raises `ValueError`; always `float` averages rounded to 2 decimals | yes | no |
| 20 | `s20_merge_sorted` | lists | Duplicates preserved; neither input list mutated | yes | yes |
| 21 | `s21_clamp_percent` | math | Preserves `int` vs `float` inside `[0, 100]` | yes | no |
| 22 | `s22_gcd_lcm` | math | `(0, 0)` raises `ValueError`; handles negative inputs as non-negative `(g, l)` | yes | yes |
| 23 | `s23_compound_interest` | math | Negative principal/rate/years raises `ValueError`; `years == 0` preserves type | yes | no |
| 24 | `s24_valid_pin` | validation | Short-circuit guard on `None`/non-`str`; rejects all-identical digits (`"1111"`) | yes | no |
| 25 | `s25_valid_date_parts` | validation | Century leap-year rules (`1900` vs `2000`) | yes | no |
| 26 | `s26_validate_password` | validation | Short-circuit guard on `None`/non-`str`; rejects spaces | yes | yes |
| 27 | `s27_library_fine` | nested business rules | Per-type caps and `ValueError` on `days_late < 0` | yes | yes |
| 28 | `s28_ticket_price` | nested business rules | `age < 0` raises `ValueError`; seniors do not stack student discount | yes | no |
| 29 | `s29_tax_bracket` | nested business rules | `income < 0` raises `ValueError`; marginal bracket boundaries | yes | no |
| 30 | `s30_safe_get_nested` | error handling | Short-circuit guard on non-`dict`/`None`; distinguishes stored `None` from missing | yes | yes |
| 31 | `s31_parse_kv_pairs` | error handling | Splits only on first `=`; skips empty keys; `None -> {}` | yes | no |
| 32 | `s32_collect_tags` | error handling | No mutable default `extra=[]` leak; does not mutate `base`; preserves order | yes | yes |

## Three Concrete Trap Examples Caught by Verification

### 1. Order & Unhashable Items (`s02_dedupe`)
- **Tempting bad rewrite:** `def dedupe(items): return sorted(set(items))`
- **Why tests/differential catch it:** `provided_tests` (`test_order_kept` fails `[1, 2, 3] != [3, 1, 2]`, `test_unhashable_items` raises `TypeError` on `[[1]]`) and `differential` finds `input=([0, -1],)` returning `[-1, 0]` instead of `[0, -1]`.

### 2. Integer vs Float Result (`s03_average`)
- **Tempting bad rewrite:** `def average(numbers): return sum(numbers) / len(numbers) if numbers else 0`
- **Why tests/differential catch it:** In Python `2 == 2.0`, so naive equality passes, but `test_whole_result_is_int` checks `type(result) is int`, and `differential._shape()` compares type names (`'int'` vs `'float'`) on inputs like `([0],)` or `([1, 3],)`.

### 3. Input List Mutation (`s08_sort_scores`)
- **Tempting bad rewrite:** `def top_scores(scores, n): scores.sort(reverse=True); return scores[:n]`
- **Why tests/differential catch it:** `test_input_not_mutated` asserts `data == [3, 1, 2]` after the call, and `differential._call()` captures `(result, args)` so Hypothesis flags any difference in `args` after calling original vs candidate.
