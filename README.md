# momo Search Feature — Automated Test Suite

Playwright + pytest test suite for the [momo shopping site](https://www.momoshop.com.tw/) search functionality.

---

## Project Structure

```
momo-search-tests/
├── pages/
│   └── search_page.py       # Page Object Model for search interactions
├── tests/
│   └── test_search.py       # All search test scenarios
├── utils/
│   └── helpers.py           # Shared utilities / wait helpers
├── conftest.py              # Fixtures: browser, page, base config
├── pytest.ini               # pytest settings
└── requirements.txt         # Python dependencies
```

---

## Prerequisites

- Python 3.10+
- pip

---

## Setup

```bash
# 1. Clone / unzip the repo and navigate into it
cd momo-search-tests

# 2. Create and activate a virtual environment (recommended)
python -m venv .venv  # Recommand 3.12
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install Playwright browsers
playwright install chromium
```

---

## Running the Tests

```bash
# Run the full suite (headed by default for demo purposes)
pytest

# Run headless
pytest --headless

# Run a single test by name
pytest -k "test_basic_keyword_search"

# Run with verbose output
pytest -v

# Generate an HTML report
pytest --html=report.html --self-contained-html
```

---

## Test Scenarios & Rationale

| Test | What it covers | Why it matters |
|------|---------------|----------------|
| `test_basic_keyword_search` | Typing a keyword and pressing Enter returns a results page | Core happy path — if this breaks, nothing else matters |
| `test_search_via_button_click` | Submitting via the magnifier button (not Enter) | Alternative submission path; JS-driven click must trigger same flow |
| `test_results_contain_keyword` | Product titles/snippets on the results page reflect the query | Validates relevance of results, not just that *some* results appear |
| `test_search_result_count_nonzero` | At least one product card is rendered for a popular query | Guards against a silent empty-results regression on valid terms |
| `test_empty_search_does_not_navigate` | Submitting a blank query stays on home / shows no results page | Edge case: empty query should not crash or produce a useless blank SERP |
| `test_special_characters_no_crash` | Queries with `<>`, `"`, `%`, `+` don't break the page | XSS/encoding safety; broken encoding causes blank or error pages |
| `test_no_results_page_for_gibberish` | A nonsense string shows a graceful "no results" state | UX contract: the site should communicate clearly, not show an error 500 |
| `test_search_suggestions_appear` | Typing in the search box shows autocomplete/suggestion dropdown | Autocomplete is a key UX feature; it must appear and not throw JS errors |
| `test_suggestion_navigates_to_results` | Clicking a suggestion leads to a valid results page | Suggestions that don't work destroy user trust |
| `test_pagination_loads_page_two` | Navigating to page 2 of results renders a new set of products | Pagination is a critical results UX path |
| `test_sort_by_price_changes_order` | Switching sort to "price ascending" reorders product cards | Sort is a primary filtering action; wrong ordering is a high-impact bug |
| `test_search_from_results_page` | Performing a second search from within the results page | Mid-session re-search is a common user flow |

---

## Notes

- Tests run against the **live momo site**; no mocks or local servers are used.
- A `SLOW_MO` env variable can slow Playwright down for visual debugging: `SLOW_MO=500 pytest`.
- Network-dependent assertions use generous but reasonable timeouts (15 s) to reduce flakiness without masking real slowness.
- The suite avoids login-gated actions; all tested features are publicly accessible.
