import frappe

from frappe_kenya.website.seed import _upload


def execute():
	"""Swap the meetup photo shipped as the share image for the branded card every page now uses,
	unless a different image was chosen in Community Details."""
	have = frappe.db.get_single_value("Community Details", "share_image") or ""
	if have and "og-share" not in have:
		return
	url = _upload("/assets/frappe_kenya/images/og-share.jpg", "Community Details", "Community Details", "share_image")
	if url:
		frappe.db.set_single_value("Community Details", "share_image", url)
		frappe.clear_document_cache("Community Details", "Community Details")
