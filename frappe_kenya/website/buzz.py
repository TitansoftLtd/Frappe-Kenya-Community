"""The website's own fields on Buzz Event.

Buzz holds the events. What only the website needs, a recording, slides, a feedback form, photos
and whether to feature the event on the home page, goes in a Website tab this app adds to Buzz
Event as custom fields. They are created on install and checked on every migrate.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MODULE = "Frappe Kenya Website"
LINK_HELP = "A full address (https://…). Leave empty to hide it."


def fields(after):
	return [
		dict(fieldname="fk_website_tab", fieldtype="Tab Break", label="Website", insert_after=after),
		dict(
			fieldname="fk_featured",
			fieldtype="Check",
			label="Feature on the Home Page",
			insert_after="fk_website_tab",
			description="Shown at the top of the home page while it is coming up. Without one, the next event is shown.",
		),
		dict(fieldname="fk_recording_link", fieldtype="Data", options="URL", label="Recording", insert_after="fk_featured", description="YouTube or Vimeo address, played on the event's page once it has ended. " + LINK_HELP),
		dict(fieldname="fk_column", fieldtype="Column Break", insert_after="fk_recording_link"),
		dict(fieldname="fk_slides_link", fieldtype="Data", options="URL", label="Slides", insert_after="fk_column", description=LINK_HELP),
		dict(fieldname="fk_feedback_link", fieldtype="Data", options="URL", label="Feedback Form", insert_after="fk_slides_link", description="Shown on the event's page once it has ended. " + LINK_HELP),
		dict(fieldname="fk_photos_section", fieldtype="Section Break", label="Photos", insert_after="fk_feedback_link"),
		dict(
			fieldname="fk_photos",
			fieldtype="Table",
			options="Community Event Photo",
			label="Photos",
			insert_after="fk_photos_section",
			description="Shown on the event's page once it has ended. Upload as public files.",
		),
	]


def setup():
	"""Add the Website tab to Buzz Event, after its last field."""
	if not frappe.db.exists("DocType", "Buzz Event"):
		return
	meta = frappe.get_meta("Buzz Event")
	after = [df.fieldname for df in meta.fields if not df.fieldname.startswith("fk_")][-1]
	rows = fields(after)
	for row in rows:
		row["module"] = MODULE
	create_custom_fields({"Buzz Event": rows}, update=True)
	keep_home_page()


def keep_home_page():
	"""Buzz gives its Buzz User role the home page /events, so signed-in users skip the site's home.
	Buzz restores it as a fixture on every migrate, so clear it after each one."""
	roles = frappe.get_all("Role", filters={"home_page": "/events"}, pluck="name")
	for role in roles:
		frappe.db.set_value("Role", role, "home_page", None)
	if roles:
		frappe.cache.delete_key("home_page")


def check_photos(doc, method=None):
	"""Buzz Event validate hook: photos must be public, or visitors cannot see them."""
	for row in doc.get("fk_photos") or []:
		if (row.image or "").startswith("/private/"):
			frappe.throw(frappe._("Photo {0} on the Website tab must be a public file, or website visitors cannot see it.").format(row.idx))
