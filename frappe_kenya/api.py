import frappe


def has_app_permission():
	"""Show Frappe Kenya on the apps screen to the people who manage the website's records."""
	return frappe.session.user != "Guest" and bool({"System Manager", "Website Manager"} & set(frappe.get_roles()))
