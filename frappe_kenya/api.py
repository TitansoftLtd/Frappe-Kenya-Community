import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import validate_email_address


def has_app_permission():
	"""Show Frappe Kenya on the apps screen to the people who manage the website's records."""
	return frappe.session.user != "Guest" and bool({"System Manager", "Website Manager"} & set(frappe.get_roles()))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def subscribe(email: str):
	"""The website footer's sign-up form. Emails a link that adds the address to the Newsletter Email
	Group in Community Details once clicked, so nobody is signed up without their consent. The group is
	never taken from the request: visitors cannot add themselves to other email groups."""
	group = frappe.db.get_single_value("Community Details", "newsletter_group")
	if not group or "newsletter" not in frappe.get_installed_apps():
		frappe.throw(_("Newsletter sign-up is not available."))
	email = (email or "").strip()
	if not validate_email_address(email):
		frappe.throw(_("Enter a valid email address."))
	from newsletter.newsletter.doctype.newsletter.newsletter import subscribe as send_confirmation

	send_confirmation(email, email_group=group)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def csrf_token():
	"""The signed-in visitor's CSRF token. Website pages are cached for everyone, so they cannot carry
	it; the sign-up form fetches it first when someone is signed in. Guests need none."""
	return frappe.sessions.get_csrf_token() if frappe.session.user != "Guest" else ""
