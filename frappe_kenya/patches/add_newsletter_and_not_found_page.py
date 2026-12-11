from frappe_kenya.website import seed


def execute():
	"""The footer newsletter sign-up gets its email group, and the site its not-found page (/404)."""
	seed.ensure_newsletter_group()
	seed.add_page("404")
