# Copyright (c) 2026, Frappe Kenya Community and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from frappe_kenya.website.records import CommunityEventRecord


class CommunityEvent(CommunityEventRecord, Document):
	pass
