"""Fill the website's doctypes with their first content from seed.json: Community Details, the
Community Pages and the Frappe apps. Events, speakers and sponsors are Buzz records.

Runs on install. Records that already exist are left alone, so edits made in the desk are never
overwritten; after this, change the website's content in the desk, not here. To add records from a
newer seed.json to an existing site, run:

	bench --site <site> execute frappe_kenya.website.seed.run
"""

import json
import os

import frappe

from frappe_kenya.website.data import APP, APP_FILES

# (doctype, field that identifies a record, seed.json key), in the order links need them created.
RECORDS = [
	("Community App Category", "category_name", "app_categories"),
	("Community App", "app_name", "apps"),
	("Community Page", "route", "pages"),
]


def load():
	with open(os.path.join(os.path.dirname(__file__), "seed.json")) as f:
		return json.load(f)


def run():
	seed = load()
	details = frappe.get_single("Community Details")
	if not details.community_name:  # never overwrite details already filled in
		details.update(seed["details"])
		details.save(ignore_permissions=True)
	for doctype, key, part in RECORDS:
		for values in seed[part]:
			if not frappe.db.exists(doctype, {key: values[key]}):
				frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)
	ensure_newsletter_group()
	upload_images()
	sync_texts()


NEWSLETTER_GROUP = "Website Subscribers"


def ensure_newsletter_group():
	"""Give the footer sign-up its own email group, unless Community Details already names one."""
	if "newsletter" not in frappe.get_installed_apps() or not frappe.db.get_single_value("Community Details", "community_name"):
		return
	if frappe.db.get_single_value("Community Details", "newsletter_group"):
		return
	if not frappe.db.exists("Email Group", NEWSLETTER_GROUP):
		frappe.get_doc({"doctype": "Email Group", "title": NEWSLETTER_GROUP}).insert(ignore_permissions=True)
	frappe.db.set_single_value("Community Details", "newsletter_group", NEWSLETTER_GROUP)
	frappe.clear_document_cache("Community Details", "Community Details")


def add_page(route):
	"""Add the seed's page at `route`, if the site does not have it."""
	if frappe.db.exists("Community Page", route):
		return
	page = next(p for p in load()["pages"] if p["route"] == route)
	frappe.get_doc({"doctype": "Community Page", **page}).insert(ignore_permissions=True)


def upload_images():
	"""Upload every image a record points to in the app's folder as a public file, and point the
	record at the upload, so the desk shows it like any other attachment and it can be replaced there."""
	for doctype in frappe.get_all("DocType", {"module": "Frappe Kenya Website"}, pluck="name"):
		meta = frappe.get_meta(doctype)
		fields = [df.fieldname for df in meta.fields if df.fieldtype in ("Attach", "Attach Image")]
		if not fields:
			continue
		if meta.issingle:
			values = frappe.db.get_singles_dict(doctype)
			for field in fields:
				if url := _upload(values.get(field), doctype, doctype, field):
					frappe.db.set_single_value(doctype, field, url)
			frappe.clear_document_cache(doctype, doctype)
			continue
		extra = ["parent", "parenttype"] if meta.istable else []
		for row in frappe.get_all(doctype, fields=["name", *fields, *extra]):
			for field in fields:
				# A child row's file is attached to its parent record, where the desk lists attachments.
				owner = (row.parenttype, row.parent, None) if meta.istable else (doctype, row.name, field)
				if url := _upload(row[field], *owner):
					frappe.db.set_value(doctype, row.name, field, url, update_modified=False)


def _upload(url, doctype, name, field):
	"""The address of an uploaded copy of `url`, if it is a file in the app's folder; else None."""
	if not (url or "").startswith(APP_FILES):
		return None
	path = frappe.get_app_path(APP, "public", url.removeprefix(APP_FILES))
	if not os.path.exists(path):
		return None
	with open(path, "rb") as f:
		content = f.read()
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": os.path.basename(path),
			"content": content,
			"is_private": 0,
			"attached_to_doctype": doctype,
			"attached_to_name": name,
			"attached_to_field": field,
		}
	)
	file.insert(ignore_permissions=True)  # the same picture uploaded twice shares one stored file
	return file.file_url


def sync_texts():
	"""Add any layout text missing from Community Details and the Community Pages.

	Runs on every migrate, before the pages are built: when the layout gains a new piece of text, this
	adds it with its first wording, and shared text the layout no longer uses is removed. Wording
	already there is never changed, only the read-only note saying where it appears."""
	seed = load()
	if frappe.db.get_single_value("Community Details", "community_name"):
		_sync(frappe.get_single("Community Details"), "shared_texts", seed["details"]["shared_texts"], prune=True)
	for page in seed["pages"]:
		if frappe.db.exists("Community Page", page["route"]):
			# Page rows override shared text, so rows added in the desk are kept.
			_sync(frappe.get_doc("Community Page", page["route"]), "texts", page.get("texts", []), prune=False)


def _sync(doc, field, wanted, prune):
	have = {row.text_key: row for row in doc.get(field)}
	keys = {item["text_key"] for item in wanted}
	changed = False
	if prune:
		for row in [row for row in doc.get(field) if row.text_key not in keys]:
			doc.remove(row)
			changed = True
	for item in wanted:
		row = have.get(item["text_key"])
		if not row:
			doc.append(field, item)
			changed = True
		elif row.description != item["description"]:
			row.description = item["description"]
			changed = True
	if changed:
		doc.save(ignore_permissions=True)
