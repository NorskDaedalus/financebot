import financebot


monthvals = {
    "january":1,
    "february":2,
    "march":3,
    "april":4,
    "may":5,
    "june":6,
    "july":7,
    "august":8,
    "september":9,
    "october":10,
    "november":11,
    "december":12,
}


def query(commands, user, timestamp):
    """Returns the current value of the [Fund].
Format: query [Fund]"""
    returned = financebot.query(commands[0])
    return f"{commands[0]} contains ${returned}."


def purchase(commands, user, timestamp):
    """Records that you purchased an [Object] at a [Place] that costs an [Amount], from a given [Fund]. If it was bought with cash, append 'cash' to the end to log it as a transfer to cash instead.
Format: purchase [Place] - [Object]; [Fund]; [Amount](; cash)"""
    location, _, subject = commands[0].partition(' - ')
    fund = commands[1]
    amount = commands[2]
    print(f"purchase command: {commands}")

    if len(commands) > 3 and commands[3].lower().strip() == 'cash':
        (sourceamount,cashamount) = financebot.transfer(source_fund=fund, target_fund="cash", amount = amount, user=user, date=timestamp, reason = subject)
        return f"Recorded a cash purchase of {amount} from {fund}. It now has {sourceamount} and cash has {cashamount}."
    else:
        return financebot.purchase(subject, fund.lower(), amount, location, date=timestamp, user=user)

def income(commands, user, timestamp):
    """Records an [Amount] of income from [Source]. May (optionally) specify no-tithe, give a second [Gross Amount], or specify that it is untaxed and needs that taken out first.
Format: income [Source]; [Amount](; no-tithe)(; gross [Gross Amount])(; untaxed)"""
    source, amount = commands[0], commands[1]

    tithe = True
    gross_income = None
    pretaxed = True
    for entry in commands[2:]:  # only the option entries - not the source or amount
        lowered = entry.lower()
        if lowered == "no-tithe":
            tithe = False
        elif lowered == "untaxed":
            pretaxed = False
        elif lowered.startswith("gross"):
            gross_income = lowered[len("gross"):].strip()
        else:
            return f"Error: Something is weird about '{entry}'. Try again."

    print(f"income command: {commands}")
    return financebot.record_income(source=source, amount=amount, tithe=tithe, gross_amount=gross_income, user=user, date=timestamp, pretaxed=pretaxed)


def budget(commands, user, timestamp):
    """Assigns an [Amount] to given [Fund]. If it's a tithe fund, append 'tithe' to the end.
Format: budget [Amount]; [Fund](; tithe)"""
    tithe = any(entry.lower() == "tithe" for entry in commands)
    return financebot.budget(fund=commands[1], amount=commands[0], user=user, tithe=tithe, date=timestamp)


def monthly(commands, user, timestamp):
    """Returns how much has been budgeted and spent in a given [Fund]. May (optionally) specify a [Month] and [Year] to check history.
Format: monthly [Fund](; [Month])(; [Year])"""
    fund = commands[0]
    month = monthvals[commands[1].lower()] if len(commands) > 1 else None
    year = int(commands[2]) if len(commands) > 2 else None
 
    (month_ts, budgeted, spent) = financebot.monthly_records(fund, month, year)
    if month_ts is None:
        return "No records for requested month."
    month_year = month_ts.strftime("%B %Y")
    return f"{fund} has spent ${spent} of ${budgeted} assigned in {month_year}."

def funds(commands, user, timestamp):
    """List all funds. (Optionally) specify a [Category] to limit your search to.
Format: funds ([Category])"""
    category = commands[0] if commands else None
    results = financebot.list_funds(category)
    return "Funds:" + "".join(f"\n{line}" for line in results)

    
def transfer(commands, user, timestamp):
    """Transfer an [Amount] from a [Source] fund to a [Target] fund.
Format: transfer [Amount]; [Source]; [Target]"""
    amount, source, target = commands[0], commands[1], commands[2]
    (new_source, new_target) = financebot.transfer(source, target, amount, user=user, date=timestamp)
    return f"Transferred {amount} from {source} to {target}. New values are {new_source} and {new_target} respectively."
 
 
def gas(commands, user, timestamp):
    """Record a purchase of gas from [Place] of X [Gallons], costing [Price] at Zephyr's [Mileage].
Format: gas [Place]; [Price]; [Gallons]; [Mileage]"""
    place, price, gallons, mileage = commands[0], commands[1], commands[2], commands[3]
 
    purchase_result = financebot.purchase('Gas', 'gas', price, place, date=timestamp, user=user)
    gas_result = financebot.record_gas(place, price, gallons, mileage, timestamp)
    return gas_result + purchase_result


