"""Speakers are shown only on their event's page: remove the speakers page, its menu links and the
Speakers section from the community pages."""

import frappe

SPEAKERS = "/speakers"


def execute():
	if frappe.db.exists("Community Page", "speakers"):
		frappe.delete_doc("Community Page", "speakers", ignore_permissions=True, force=True)
	for name in frappe.get_all("Community Page", pluck="name"):
		page = frappe.get_doc("Community Page", name)
		rows = [row for row in page.sections if row.section == "Speakers"]
		for row in rows:
			page.remove(row)
		if rows:
			page.save(ignore_permissions=True)
	if not frappe.db.get_single_value("Community Details", "community_name"):
		return
	details = frappe.get_single("Community Details")
	changed = False
	for field in ("menu_items", "footer_links"):
		for row in [row for row in details.get(field) if (row.link or "").rstrip("/") == SPEAKERS]:
			details.remove(row)
			changed = True
	for row in details.menu_items:
		lines = (row.get("highlight_for") or "").splitlines()
		kept = [line for line in lines if line.strip().rstrip("/") != SPEAKERS]
		if kept != lines:
			row.highlight_for = "\n".join(kept)
			changed = True
	if changed:
		details.save(ignore_permissions=True)
