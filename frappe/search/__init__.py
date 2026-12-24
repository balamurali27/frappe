# Copyright (c) 2020, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

import frappe
from frappe.search.full_text_search import FullTextSearch
from frappe.search.website_search import WebsiteSearch
from frappe.utils import cint, cstr

# each word makes the search slower, and a guest can send the query
MAX_QUERY_LENGTH = 200
MAX_QUERY_WORDS = 20


@frappe.whitelist(allow_guest=True)
def web_search(query, scope=None, limit=20):
	limit = cint(limit)
	query = " ".join(cstr(query)[:MAX_QUERY_LENGTH].split()[:MAX_QUERY_WORDS])
	ws = WebsiteSearch(index_name="web_routes")
	return ws.search(query, scope, limit)
