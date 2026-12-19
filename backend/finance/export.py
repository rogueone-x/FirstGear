import csv
from io import StringIO


def amount(paise):
    rupees, fraction = divmod(paise, 100)
    return f"{rupees}.{fraction:02d}"


def text(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def business_csv(data):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Period", "From (IST)", "Through (IST)", "Section", "Name",
                     "INR", "Count", "Total", "Percent", "Minutes"])
    window = [data["period"], data["from_date"], data["to_date"]]

    def row(section, name, money=None, count="", total="", percent="", minutes=""):
        writer.writerow([*window, section, text(name), "" if money is None else amount(money),
                         count, total, percent, minutes])

    if data["has_data"]:
        for course in data["courses"]:
            row("School", course["name"], course["amount_paise"])
        for key in ("extra_lessons", "licence_services", "refresher_lessons", "school_charges"):
            row("School", key.replace("_", " ").capitalize(), data[key + "_paise"])
        row("Government", "Government fees", data["government_fees_paise"])
        for method, value in data["receipts_by_method_paise"].items():
            row("Received", method, value)
        row("Received", "Total", data["receipts_paise"])
    for key, name in (("first_try", "First-try passes"), ("conversion", "Enquiries enrolled")):
        ratio = data[key]
        row("Outcomes", name, count=ratio["count"], total=ratio["total"], percent=ratio["percent"])
    for vehicle in data["vehicles"]:
        row("Costs and breakdowns", vehicle["name"], vehicle["cost_paise"], vehicle["breakdowns"])
    for instructor in data["instructors"]:
        row("Teaching pay", instructor["name"], instructor["pay_paise"], minutes=instructor["minutes"])
    for due in data["dues"]:
        row("Balance due as of today", due["learner"], due["balance_paise"])
    return output.getvalue().encode("utf-8-sig")
