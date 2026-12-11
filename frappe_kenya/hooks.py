app_name = "frappe_kenya"
app_title = "Frappe Kenya"
app_publisher = "Frappe Kenya Community"
app_description = "Website and events for the Frappe Kenya Community"
app_email = "info@titansoft.africa"
app_license = "gpl-3.0"

# builder hosts the public pages, which website/build.py generates from the desk records. Events,
# speakers, hosts, venues and sponsors come from Buzz.
required_apps = ["builder", "buzz"]

# Frappe Kenya on the apps screen opens its workspace, whose sidebar lists the website's doctypes
# (see frappe_kenya_website/sidebar and dock/).
app_home = "/desk/frappe-kenya"
app_logo_url = "/assets/frappe_kenya/images/brand/fkc-icon-blue-tile.svg"

# The workspace's number cards live in frappe_kenya_website/number_card; Frappe only imports that
# folder when an app names it here.
importable_doctypes = ["Number Card"]

add_to_apps_screen = [
	{
		"name": "frappe_kenya",
		"logo": "/assets/frappe_kenya/images/brand/fkc-icon-blue-tile.svg",
		"title": "Frappe Kenya",
		"route": "/desk/frappe-kenya",
		"has_permission": "frappe_kenya.api.has_app_permission",
	}
]

# Installation
# ------------
# Fill the doctypes from website/seed.json, then build the pages from them.
after_install = ["frappe_kenya.website.buzz.setup", "frappe_kenya.website.seed.run", "frappe_kenya.website.build.rebuild"]
# Add the Website tab to Buzz Event and layout text new in this version, then rebuild, so a deploy
# keeps the site current.
after_migrate = [
	"frappe_kenya.website.buzz.setup",
	"frappe_kenya.website.seed.sync_texts",
	"frappe_kenya.website.build.rebuild",
]

# Scheduled Tasks
# ---------------
# Pages are pre-built. An event moves from "upcoming" to "past" when it ends, so check every hour
# and rebuild only when one has. The announcement bar starts and ends by date: rebuild daily too.
scheduler_events = {
	"hourly": ["frappe_kenya.website.data.rebuild_if_events_moved"],
	"daily": ["frappe_kenya.website.data.queue_rebuild"],
}

# Builder pages are not a web-view doctype, so Frappe's own sitemap never lists them. These serve
# /sitemap.xml, /llms.txt and a calendar file for each event (/calendar/<slug>.ics).
page_renderer = [
	"frappe_kenya.seo.SitemapPage",
	"frappe_kenya.seo.LlmsTxtPage",
	"frappe_kenya.seo.EventCalendarPage",
]

# Saving, deleting or renaming a Buzz record the website shows rebuilds the pages within a minute.
_rebuild = {
	"on_update": "frappe_kenya.website.data.on_buzz_change",
	"on_trash": "frappe_kenya.website.data.on_buzz_change",
	"after_rename": "frappe_kenya.website.data.on_buzz_change",
}
# The speakers page was removed: speakers are shown on their event's page.
website_redirects = [{"source": "/speakers", "target": "/events"}]

doc_events = {
	"Buzz Event": {**_rebuild, "validate": "frappe_kenya.website.buzz.check_photos"},
	"Speaker Profile": _rebuild,
	"Event Host": _rebuild,
	"Event Venue": _rebuild,
	"Event Sponsor": _rebuild,
	"Sponsorship Tier": _rebuild,
	"Event Talk": _rebuild,
}
