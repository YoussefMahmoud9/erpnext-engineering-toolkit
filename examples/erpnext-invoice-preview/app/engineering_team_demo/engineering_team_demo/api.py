"""Minimal invoice reads using the caller's existing ERPNext permissions."""

import frappe
from frappe import _


@frappe.whitelist(methods=["GET"])
def preview_sales_invoice(name=None):
    """Return five preview fields after document and field permission checks.

    No invoice lifecycle operation runs here. Frappe handles authentication and
    method restrictions; explicit authorization also protects direct calls.
    """
    if frappe.session.user == "Guest":
        frappe.throw(_("Please sign in to preview invoices."), frappe.PermissionError)
    if not isinstance(name, str) or not name.strip() or len(name) > 140:
        frappe.throw(_("Enter a valid saved invoice name."), frappe.ValidationError)

    doc = frappe.get_doc("Sales Invoice", name.strip())
    doc.check_permission("read")
    fields = ("customer_name", "company", "currency", "grand_total", "docstatus")
    # Custom metadata may raise a field's permlevel. A document read alone
    # must not expose a field hidden from this caller by that configuration.
    permitted_fields = set(doc.meta.get_permitted_fieldnames(permission_type="read"))
    # docstatus is a standard document column rather than a DocField; its
    # access follows the document read check above.
    if not (set(fields) - {"docstatus"}).issubset(permitted_fields):
        frappe.throw(_("You cannot read all invoice preview fields."), frappe.PermissionError)
    return {field: doc.get(field) for field in fields}
