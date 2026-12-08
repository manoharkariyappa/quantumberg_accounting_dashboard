import frappe
from frappe import _
from frappe.utils import add_months, flt, get_first_day, getdate, nowdate


@frappe.whitelist()
def set_default_company(company: str) -> str:
	"""Set the logged-in user's default Company."""
	if not company or not frappe.db.exists("Company", company):
		frappe.throw(_("Company {0} does not exist.").format(company))

	if not frappe.has_permission("Company", "read", doc=company):
		frappe.throw(_("You do not have permission to use this Company."), frappe.PermissionError)

	frappe.defaults.set_user_default("Company", company)
	return company


@frappe.whitelist()
def set_user_language(language: str) -> str:
	"""Set the language of the logged-in user."""
	if not language or not frappe.db.exists("Language", language):
		frappe.throw(_("Language {0} is not available.").format(language))

	if not frappe.db.get_value("Language", language, "enabled"):
		frappe.throw(_("Language {0} is disabled.").format(language))

	frappe.db.set_value(
		"User", frappe.session.user, "language", language, update_modified=False
	)
	frappe.clear_cache(user=frappe.session.user)
	return language


@frappe.whitelist()
def get_kpi_trends(company=None, from_date=None, to_date=None, months=6):
	"""Return month-by-month series for the dashboard KPI sparklines.

	Flow metrics (income, expense, profit) use the movement within each month.
	Balance metrics (receivables, payables, cash, inventory, assets) use the
	running balance across the selected window.
	"""
	keys = [
		"receivable",
		"payable",
		"cash",
		"inventory",
		"income",
		"expense",
		"profit",
		"assets",
	]

	empty = {"labels": [], **{key: [] for key in keys}}

	if not frappe.db.exists("DocType", "GL Entry"):
		return empty

	end = getdate(to_date or nowdate())

	try:
		months = int(months or 6)
	except (TypeError, ValueError):
		months = 6

	months = max(3, min(months, 12))
	cursor = get_first_day(end)
	month_list = []

	for _index in range(months):
		month_list.append(cursor)
		cursor = get_first_day(add_months(cursor, -1))

	month_list.reverse()
	labels = [month.strftime("%b %y") for month in month_list]
	month_keys = [month.strftime("%Y-%m") for month in month_list]

	if not month_keys:
		return empty

	params = {
		"start": str(month_list[0]),
		"end": str(end),
		"company": company or None,
	}

	rows = frappe.db.sql(
		"""
		SELECT
			DATE_FORMAT(gl.posting_date, '%%Y-%%m') AS ym,
			acc.root_type AS root_type,
			acc.account_type AS account_type,
			SUM(gl.debit) AS debit,
			SUM(gl.credit) AS credit
		FROM `tabGL Entry` gl
		INNER JOIN `tabAccount` acc ON acc.name = gl.account
		WHERE gl.is_cancelled = 0
			AND gl.posting_date BETWEEN %(start)s AND %(end)s
			AND (%(company)s IS NULL OR gl.company = %(company)s)
		GROUP BY ym, acc.root_type, acc.account_type
		""",
		params,
		as_dict=True,
	)

	movements = {
		key: {
			"receivable": 0.0,
			"payable": 0.0,
			"cash": 0.0,
			"inventory": 0.0,
			"income": 0.0,
			"expense": 0.0,
			"assets": 0.0,
		}
		for key in month_keys
	}

	opening_rows = frappe.db.sql(
		"""
		SELECT
			acc.root_type AS root_type,
			acc.account_type AS account_type,
			SUM(gl.debit) AS debit,
			SUM(gl.credit) AS credit
		FROM `tabGL Entry` gl
		INNER JOIN `tabAccount` acc ON acc.name = gl.account
		WHERE gl.is_cancelled = 0
			AND gl.posting_date < %(start)s
			AND (%(company)s IS NULL OR gl.company = %(company)s)
		GROUP BY acc.root_type, acc.account_type
		""",
		params,
		as_dict=True,
	)

	running = {
		"receivable": 0.0,
		"payable": 0.0,
		"cash": 0.0,
		"inventory": 0.0,
		"assets": 0.0,
	}

	for row in opening_rows:
		debit = flt(row.debit)
		credit = flt(row.credit)

		if row.account_type == "Receivable":
			running["receivable"] += debit - credit
		elif row.account_type == "Payable":
			running["payable"] += credit - debit
		elif row.account_type in ("Bank", "Cash"):
			running["cash"] += debit - credit
		elif row.account_type == "Stock":
			running["inventory"] += debit - credit

		if row.root_type == "Asset":
			running["assets"] += debit - credit

	for row in rows:
		bucket = movements.get(row.ym)

		if not bucket:
			continue

		debit = flt(row.debit)
		credit = flt(row.credit)

		if row.root_type == "Income":
			bucket["income"] += credit - debit
		elif row.root_type == "Expense":
			bucket["expense"] += debit - credit

		if row.account_type == "Receivable":
			bucket["receivable"] += debit - credit
		elif row.account_type == "Payable":
			bucket["payable"] += credit - debit
		elif row.account_type in ("Bank", "Cash"):
			bucket["cash"] += debit - credit
		elif row.account_type == "Stock":
			bucket["inventory"] += debit - credit

		if row.root_type == "Asset":
			bucket["assets"] += debit - credit

	series = {key: [] for key in keys}

	for key in month_keys:
		bucket = movements[key]

		for balance_key in running:
			running[balance_key] += bucket[balance_key]
			series[balance_key].append(round(running[balance_key], 2))

		series["income"].append(round(bucket["income"], 2))
		series["expense"].append(round(bucket["expense"], 2))
		series["profit"].append(
			round(bucket["income"] - bucket["expense"], 2)
		)

	return {"labels": labels, **series}
