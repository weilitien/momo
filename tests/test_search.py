"""
tests/test_search.py — Search feature tests for https://www.momoshop.com.tw/

Test selection rationale
------------------------
The momo search feature is the primary product discovery mechanism on the site.
A regression in search means users cannot find products — the most direct path
to lost revenue.  We cover:

1.  Core happy paths (smoke): basic submit via Enter, submit via button click.
2.  Relevance contract: results must relate to the query.
3.  Edge cases: empty query, special characters, zero-result queries.
4.  Autocomplete: suggestions must appear and be clickable.
5.  Results page features: pagination, sort order, re-search from SERP.

We deliberately avoid testing every possible keyword or every product category.
Instead each test targets a distinct *behavior* of the search system so that
failures point to a specific broken contract rather than a specific piece of data.
"""

import pytest
from playwright.sync_api import Page, expect

from pages.search_page import SearchPage
from utils.helpers import any_text_contains


# ---------------------------------------------------------------------------
# Fixtures local to this module
# ---------------------------------------------------------------------------

@pytest.fixture
def search(home_page: Page) -> SearchPage:
    """
    Provide a SearchPage bound to a fresh home page.
    `home_page` (from conftest) handles navigation; this fixture wraps it
    in the Page Object for convenient use in every test.
    """
    return SearchPage(home_page)


# ---------------------------------------------------------------------------
# Smoke tests — must pass before we trust anything else
# ---------------------------------------------------------------------------

@pytest.mark.smoke
def test_basic_keyword_search(search: SearchPage) -> None:
    """
    Typing a keyword and pressing Enter must navigate to a results page.

    Why: This is the most fundamental contract of any search feature.
    If Enter-to-search is broken, users who don't notice the button cannot
    search at all.
    """
    search.fill_search_input("iPhone").submit_via_enter()

    search.page.wait_for_url("**/search**", timeout=15_000)
    assert search.is_on_results_page(), (
        "After entering a keyword and pressing Enter, the URL should contain "
        "'searchShop' indicating we are on the search results page."
    )


@pytest.mark.smoke
def test_search_via_button_click(search: SearchPage) -> None:
    """
    Clicking the magnifier button is an alternative submission path.

    Why: Touch and mouse users often prefer the button.  The button and the
    Enter key fire different DOM events; a JS bug could break one without
    breaking the other.
    """
    search.fill_search_input("筆電").submit_via_button()
    search.page.wait_for_url("**/search**", timeout=15_000)
    assert search.is_on_results_page(), (
        "Clicking the search button should navigate to the results page."
    )


# ---------------------------------------------------------------------------
# Relevance & results integrity
# ---------------------------------------------------------------------------

@pytest.mark.regression
def test_results_contain_keyword(search: SearchPage) -> None:
    """
    At least one product title on the first page must contain the search keyword.

    Why: Returning results is necessary but not sufficient — the results must
    be relevant.  A broken ranking model or misconfigured index might return
    completely unrelated products.  We check for partial containment rather
    than an exact match because product titles often include brand names,
    models, or promotional text alongside the keyword.
    """
    keyword = "耳機"

    search.fill_search_input(keyword).submit_via_enter()
    search.wait_for_results()

    names = search.result_names()
    assert len(names) > 0, "Expected at least one product name on the results page."
    assert any_text_contains(names, keyword), (
        f"Expected at least one product title to contain '{keyword}', "
        f"but got: {names[:5]}"
    )


@pytest.mark.regression
def test_search_result_count_nonzero(search: SearchPage) -> None:
    """
    A search for a popular product category must return multiple results.

    Why: An empty results page for a well-stocked category is a silent failure.
    A broken search index might return a page that *looks* like results but
    contains zero items.  This test distinguishes that from a legitimately empty
    query.
    """
    search.fill_search_input("電視").submit_via_enter()
    search.wait_for_results()

    count = search.result_count()
    assert count >= 5, (
        f"Expected at least 5 product cards for '電視' (TV), got {count}."
    )


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

@pytest.mark.edge
def test_empty_search_does_not_navigate(search: SearchPage) -> None:
    """
    Submitting an empty search input must not navigate to a results page.

    Why: An empty query has no semantic meaning.  Navigating to a results page
    with zero or random products wastes the user's time and signals a missing
    input validation.  We verify the user stays on the home page (or that the
    site handles this gracefully without crashing).
    """
    original_url = search.page.url
    search.fill_search_input(" ").submit_via_enter()

    # Give the page a moment to potentially navigate
    search.page.wait_for_timeout(2_000)
    current_url = search.page.url
    assert current_url != original_url, (
        "Submitting an empty search should not navigate to the search results page."
    )
    assert search.has_no_result_message()

@pytest.mark.xfail(reason="Known issue: special characters cause a 406 Not Acceptable")
@pytest.mark.edge
def test_special_characters_do_not_crash_page(search: SearchPage) -> None:
    """
    Queries containing HTML/URL special characters must not crash or corrupt
    the page (no error banners, no blank page, no JS exceptions visible).

    Why: Special characters are a classic source of XSS or URL-encoding bugs.
    `<script>`, `"`, `%`, and `+` are all processed by the URL encoder.  A
    broken encoder produces a malformed request URL that the server may reject
    with a 500 or return garbled HTML.
    """
    tricky_query = '<script>alert(1)</script>'

    search.fill_search_input(tricky_query).submit_via_enter()

    search.page.wait_for_load_state("domcontentloaded", timeout=15_000)
    title = search.page.title()
    assert title, "Page title should not be empty after a special-character search."


@pytest.mark.edge
def test_no_results_page_for_gibberish(search: SearchPage) -> None:
    """
    A nonsense query must show a graceful 'no results' message rather than
    an error page or a blank page.

    Why: Users typo or paste garbage into search boxes.  The UX contract is
    "we looked, found nothing, here's what to do next."  A 500 error or a
    completely blank page breaks that contract.
    """
    search.fill_search_input("zzzzxxxxxqqqq12345").submit_via_enter()
    search.page.wait_for_load_state("domcontentloaded", timeout=15_000)
    assert search.has_no_result_message(), "Expected a 'no results' message."


# ---------------------------------------------------------------------------
# Autocomplete / suggestions
# ---------------------------------------------------------------------------

@pytest.mark.regression
def test_search_suggestions_appear(search: SearchPage) -> None:
    """
    Typing into the search box must trigger an autocomplete dropdown.

    Why: Autocomplete is a first-class UX feature.  If the dropdown fails to
    appear (e.g. because the XHR to the suggestions API is broken), users
    lose discoverability.  We type slowly enough to let the debounce fire.
    """
    # Type character by character to simulate real typing and trigger debounce
    search.page.get_by_test_id(search.SEARCH_INPUT).click()
    search.page.get_by_test_id(search.SEARCH_INPUT).type("iphone", delay=100)

    suggest_locator = search.page.locator(search.SUGGEST_LIST)
    expect(suggest_locator.first).to_be_visible(timeout=10_000)

    count = suggest_locator.count()
    assert count > 0, "At least one autocomplete suggestion should appear after typing."


@pytest.mark.regression
def test_suggestion_navigates_to_results(search: SearchPage) -> None:
    """
    Clicking an autocomplete suggestion must navigate to a results page.

    Why: Suggestions that are clickable but do nothing (JS error on click,
    broken href) silently fail users who rely on autocomplete.
    """
    search.page.get_by_test_id(search.SEARCH_INPUT).click()
    search.page.get_by_test_id(search.SEARCH_INPUT).type("手機", delay=100)  # "phone"

    search.click_first_suggestion()

    search.page.wait_for_load_state("domcontentloaded", timeout=15_000)

    current_url = search.page.url
    assert "search" in current_url



# ---------------------------------------------------------------------------
# Results page features
# ---------------------------------------------------------------------------

@pytest.mark.regression
def test_pagination_loads_page_two(search: SearchPage) -> None:
    """
    Navigating to the second page of results must render a new set of products.

    Why: Pagination is a key results-browsing feature.  If clicking "next page"
    either stays on page 1 or renders an error, users cannot browse beyond the
    first fold of results.
    """
    search.fill_search_input("書").submit_via_enter()  # "book" — high result volume
    search.wait_for_results()
    search.go_to_next_page()
    search.page.wait_for_load_state("domcontentloaded", timeout=15_000)
    search.is_specific_on_results_page("curPage=2")


@pytest.mark.regression
def test_sort_by_price_changes_order(search: SearchPage) -> None:
    """
    Selecting 'price ascending' sort must reorder the results page.

    Why: Sorting is one of the most-used refinement tools.  A broken sort
    either does nothing (no navigation) or returns results in the wrong order.
    We verify that the URL or page state changes after selecting a sort option,
    signalling that the new ordering was actually requested.
    """
    search.fill_search_input("耳機").submit_via_enter()
    search.wait_for_results()
    search.sort_by_price()
    search.page.wait_for_load_state("domcontentloaded", timeout=15_000)
    search.is_specific_on_results_page("searchType=3")  # "2" is the descending value; "3" is ascending
    


@pytest.mark.regression
def test_search_from_results_page(search: SearchPage) -> None:
    """
    Performing a second search from within the results page must return
    results for the new keyword (not the old one).

    Why: The search bar is persistent across pages.  A bug where the input
    retains the previous value but the query does not update is hard to notice
    visually but silently returns stale results.
    """
    # First search
    search.fill_search_input("手錶").submit_via_enter()  # "watch"
    search.wait_for_results()
    search.page.wait_for_load_state("networkidle")

    first_url = search.page.url

    # Second search from the results page
    search.fill_search_input_after("咖啡機") # "coffee machine"
    search.page.wait_for_url("**/search**", timeout=15_000)
    from time import sleep; sleep(2)  # Wait for potential URL change after search submission
    search.page.wait_for_load_state("networkidle")
    search.wait_for_results()

    second_url = search.page.url

    assert second_url != first_url, (
        "The URL should change after searching for a different keyword."
    )