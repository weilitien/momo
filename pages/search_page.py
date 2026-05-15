"""
pages/search_page.py — Page Object Model for momo search functionality.

Design philosophy:
- Selectors are co-located here, not scattered across tests.  When the site
  changes a class name, we fix one file instead of hunting through tests.
- Methods return self (fluent interface) where chaining makes sense, or
  concrete values when the test needs to assert on them.
- Wait strategies are explicit: we prefer waiting for a visible element over
  arbitrary time.sleep() calls.  This makes the suite fast when the site is
  snappy and tolerant when it is slow.
"""

from __future__ import annotations
from playwright.sync_api import Page, Locator


class SearchPage:
    """Encapsulates all interactions with the momo search feature."""

    # ------------------------------------------------------------------
    # Selectors
    # The momo site uses both id and class-based selectors.  We prefer
    # the most stable identifiers; ids are used where available.
    # ------------------------------------------------------------------
    POPUP_CLOSE = ".mx-auto > svg"
    # Search bar and submit button (header, present on every page)
    SEARCH_INPUT = "header-search-input"
    SEARCH_BUTTON = "header-search-button"
    SERACH_BUTTON_ID = "#header-search-button"

    # Results page indicators
    RESULT_ITEMS = "a.keyword_line-name-link"           # Each product card on SERP
    RESULT_ITEM_NAME = "h3.prdName"           # Product name inside a card
    INPUT_VALUE = "#header-search-input"
    NO_RESULT_MSG = ".noSearchResultWrapper"

    # Pagination
    PAGINATION_NEXT = "下一頁"

    # Sort dropdown
    SORT_DROPDOWN = "select#saleMethodSort, select[name='saleMethodSort'], .sortBar select"

    PRICE_SORT = "li.priceHeight"

    # Autocomplete / suggestion dropdown
    SUGGEST_LIST = "div.absolute.top-full button[type='button']"
    

    def __init__(self, page: Page) -> None:
        self.page = page

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def dismiss_popup_if_present(self, timeout=5_000) -> SearchPage:
        try:
            self.page.locator(self.POPUP_CLOSE).first.wait_for(state="visible", timeout=timeout)
            self.page.locator(self.POPUP_CLOSE).first.click()
        except Exception:
            pass  # if pop-up doesn't appear, we can ignore the timeout exception and proceed with tests 
        return self

    def fill_search_input(self, keyword: str) -> SearchPage:
        """Type a keyword into the search input, clearing any prior value."""
        self.page.get_by_test_id(self.SEARCH_INPUT).click()
        self.page.get_by_test_id(self.SEARCH_INPUT).fill(keyword)
        return self
    
    def fill_search_input_after(self, keyword: str) -> SearchPage:
        """Type a keyword into the search input after clearing it with backspaces."""
        self.page.locator(self.INPUT_VALUE).click()
        self.page.locator(self.INPUT_VALUE).fill("")  # Clear the input
        self.page.locator(self.INPUT_VALUE).type(keyword, delay=80)
        self.page.locator(self.SERACH_BUTTON_ID).click()  # Submit the search after typing
        return self

    def submit_via_enter(self) -> SearchPage:
        """Submit the search query by pressing Enter."""
        self.page.get_by_test_id(self.SEARCH_INPUT).press("Enter")
        return self

    def submit_via_button(self) -> SearchPage:
        """Submit the search query by clicking the magnifier button."""
        self.page.get_by_test_id(self.SEARCH_BUTTON).click()
        return self
    
    def check_input_value(self) -> str:
        """Return the current value of the search input."""
        return self.page.locator(self.INPUT_VALUE).input_value()

    def wait_for_results(self) -> SearchPage:
        """Block until at least one product card is visible."""
        self.page.locator(self.RESULT_ITEMS).first.wait_for(state="visible")
        return self

    def click_first_suggestion(self) -> SearchPage:
        """
        Click the first item in the autocomplete dropdown.
        We wait for the list to appear because the suggestions are fetched
        asynchronously; pressing a key does not guarantee instant rendering.
        """
        self.page.locator(self.SUGGEST_LIST).first.wait_for(state="visible")
        self.page.locator(self.SUGGEST_LIST).first.click()
        return self

    def go_to_next_page(self) -> SearchPage:
        """Click the 'next page' pagination link."""
        self.page.get_by_text(self.PAGINATION_NEXT).nth(1).click()
        return self
    
    def sort_by_price(self) -> SearchPage:
        """Sort results by price."""
        self.page.locator(self.PRICE_SORT, has_text="價格").click()
        return self

    # ------------------------------------------------------------------
    # Queries / Assertions helpers
    # ------------------------------------------------------------------

    def result_count(self) -> int:
        """Return the number of product cards currently rendered."""
        return self.page.locator(self.RESULT_ITEM_NAME).count()

    def result_names(self) -> list[str]:
        """Return the visible text of every product name on the page."""
        return self.page.locator(self.RESULT_ITEM_NAME).all_inner_texts()

    def is_on_results_page(self) -> bool:
        """True if the URL contains the SERP path."""
        return "search" in self.page.url
    
    def is_specific_on_results_page(self, keyword: str) -> bool:
        """True if the URL contains the SERP path and the keyword."""
        return keyword in self.page.url

    def has_no_result_message(self) -> bool:
        """True if the page shows a 'no results' notice."""
        locator: Locator = self.page.locator(self.NO_RESULT_MSG)
        locator.wait_for(timeout=5000)
        return locator.count() > 0
