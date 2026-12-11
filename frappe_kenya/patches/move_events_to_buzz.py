"""Events, speakers and sponsors moved to Buzz. Remove this app's old doctypes for them, and give
Buzz back its Event Sponsor doctype where an earlier version of this app replaced it with a child
table of the same name."""

import frappe

MODULE = "Frappe Kenya Website"
OLD = ["Community Event", "Community Speaker", "Community Partner", "Event Speaker", "Event Agenda Item", "Event Photo", "Event Sponsor"]


def execute():
	buzz = "buzz" in frappe.get_installed_apps()
	for doctype in OLD:
		if frappe.db.get_value("DocType", doctype, "module") != MODULE:
			continue
		if doctype == "Event Sponsor" and buzz:
			# Its table is Buzz's and holds Buzz's sponsors: deleting the DocType would drop it.
			# Put Buzz's definition back over it instead.
			frappe.reload_doc("events", "doctype", "event_sponsor", force=True)
			continue
		frappe.delete_doc("DocType", doctype, ignore_permissions=True, force=True, ignore_missing=True)
	# The workspace's number cards for the old doctypes.
	for card in ("Speakers on Website", "Partners on Website"):
		if frappe.db.get_value("Number Card", card, "module") == MODULE:
			frappe.delete_doc("Number Card", card, ignore_permissions=True, force=True)
