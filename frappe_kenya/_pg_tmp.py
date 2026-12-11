import frappe
def run():
    for p in frappe.get_all("Builder Page", fields=["route","project_folder","published"], order_by="route"): print(p.route, p.project_folder, p.published)
