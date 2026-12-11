"""Behaviour shared by the doctypes whose records appear on the public website.

Saving, deleting or renaming one queues a rebuild of the Builder pages (see data.queue_rebuild), so
the site shows the change within a minute or so.
"""

import re

import frappe
from frappe import _

from frappe_kenya.website import data

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class CommunityRecord:
	image_fields = ()

	def validate(self):
		for field in self.image_fields:
			if (self.get(field) or "").startswith("/private/"):
				label = self.meta.get_label(field)
				frappe.throw(_("{0} must be a public file, or website visitors cannot see it. Remove it and upload it again with Private unticked.").format(label))
		for df in self.meta.fields:
			if df.fieldtype == "Color" and self.get(df.fieldname) and not HEX.match(self.get(df.fieldname)):
				frappe.throw(_("{0} must be a colour written as # and six letters or digits, e.g. #0270C9.").format(df.label))
		for df in self.meta.fields:
			if df.fieldtype == "Data" and df.fieldname.endswith("_link") and self.get(df.fieldname):
				check_link(self.get(df.fieldname), df.label)

	def on_update(self):
		data.queue_rebuild()

	def on_trash(self):
		data.queue_rebuild()

	def after_rename(self, old, new, merge=False):
		data.queue_rebuild()


def check_link(link, label):
	link = link.strip()
	if not link.startswith(("https://", "http://", "mailto:", "/", "#")):
		frappe.throw(_("{0} must start with https://, mailto: or / (a page of this site).").format(label))


class CommunityPage(CommunityRecord):
	def validate(self):
		super().validate()
		self.route = (self.route or "").strip().strip("/").lower()
		if not all(SLUG.match(part) for part in self.route.split("/")):
			frappe.throw(_("Page Address can only use lowercase letters, numbers, single hyphens and /, e.g. code-of-conduct."))
		if self.route.startswith(data.EVENT_HUB + "/"):
			frappe.throw(_("Addresses under /{0}/ belong to events. Choose a different Page Address.").format(data.EVENT_HUB))
		from frappe_kenya.website import build

		allowed = build.allowed_sections(build.page_kind(self.route))
		for row in self.sections:
			if row.section not in allowed:
				frappe.throw(_("Row {0} of Page Sections: this page cannot show {1}. It can show: {2}.").format(row.idx, frappe.bold(row.section), ", ".join(allowed)))
