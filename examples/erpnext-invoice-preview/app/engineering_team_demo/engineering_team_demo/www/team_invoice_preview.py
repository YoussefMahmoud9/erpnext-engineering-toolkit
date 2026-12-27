"""Keep authentication state out of shared website caches."""

import frappe

no_cache = 1
sitemap = 0


def get_context(context):
    context.no_cache = 1
    context.is_authenticated = frappe.session.user != "Guest"
