import sqlalchemy
import datetime
from decimal import Decimal

import settings



# Building the URL this way (rather than an f-string) makes sure any special
# characters in the username/password get escaped correctly.
engine = sqlalchemy.create_engine(
    sqlalchemy.engine.URL.create(
        "postgresql",
        username=settings.PSQL["pg_user"],
        password=settings.PSQL["pg_password"],
        host=settings.PSQL["server_ip_address"],
        port=5432,
        database=settings.PSQL["db"],
    )
)

unsorted_fund = settings.FUNDS["unsorted_fund"]
unsorted_tithe = settings.FUNDS["unsorted_tithe"]
taxfee_fund = settings.FUNDS["taxfee_fund"]


def _default_now(value):
    """Return `value` if given, otherwise the current time.

    `def f(date=datetime.datetime.now())` only evaluates
    `datetime.datetime.now()` once, the moment this module is first imported -
    every call that doesn't pass its own `date` would silently reuse that same
    frozen timestamp for as long as the bot process keeps running. Using None
    as the real default and computing "now" inside the function avoids that.
    """
    return value if value is not None else datetime.datetime.now()


def _as_money(value):
    """Coerce a value from user input (str, float, or Decimal) into Decimal."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


def trivial_test():
    with engine.connect() as conn:
        for row in conn.execute(sqlalchemy.text('select * from categories;')):
            print(row)

         
def get_fund_id(fund):
    fund_id = -1
    fund_name = "No Fund"
    with engine.connect() as conn:
        for row in conn.execute(sqlalchemy.text('select id, name from funds where name ilike :fund;').bindparams(fund=fund)):
            fund_id = row[0]
            fund_name = row[1]
    return (fund_id,fund_name)

def get_person(phone):
    person_id = 0
    name = "admin"
    with engine.connect() as conn:
        for row in conn.execute(sqlalchemy.text('select id, name from users where phone =:phone;').bindparams(phone=phone)):
            person_id = row[0]
            name = row[1]
    return (person_id, name)


def get_base_split_amount(fund_name):
    # This used to crash whenever the query matched zero rows: `purpose` was
    # only assigned inside the loop below, so returning it with no rows found
    # raised UnboundLocalError. Giving it a default (like `base_split`
    # already had) fixes it.
    (fund_id, fund_name) = get_fund_id(fund_name)
    purpose = "No purpose set"
    base_split = 0

    with engine.connect() as conn:
        for row in conn.execute(sqlalchemy.text('select purpose, value from general_tithe_taxes where fund_id = :fund_id;').bindparams(fund_id=fund_id)):
            purpose = row[0]
            base_split = row[1]
    return (purpose, base_split)



def query(fund):
    t = sqlalchemy.text("""select name,value from fund_values where name ilike :fund;""")
    response = f"No fund named {fund}"
    try:
        t = t.bindparams(fund=fund).columns(name=sqlalchemy.Text, value=sqlalchemy.Numeric)
        with engine.connect() as conn:
            for name, value in conn.execute(t):
                response = value
        return response
    except Exception as e:
        print(f"Error querying fund {fund}")
        return f"There was an error when querying {fund}: {e}"


def purchase(item, fund, amount, location, date=None, user=None):
    date = _default_now(date)
    amount = _as_money(amount)
    t = sqlalchemy.text("""insert into transactions (name, fund, value, entered, place, person) values (:item, :fund, (-1.0*:amount)::numeric, :timing, :location, :user);""")
    try:
        (fund_id, fund_name) = get_fund_id(fund)
        (user_id, user_name) = get_person(user)

        t = t.bindparams(item=item, fund=fund_id, amount=amount, timing=date, location=location, user=user_id)
        with engine.connect() as conn:
            conn.execute(t)
            conn.commit()

        new_value = query(fund_name)
        return f"Purchased {item} for ${amount} from {fund_name}. New value is ${new_value}."
    except Exception as e:
        print(f"Error recording purchase of {item}")
        return f"There was an issue with your purchase command: {e}"

def transfer(source_fund, target_fund, amount, user=None, date=None, reason=None, place = 'Internal transfer'):
    date = _default_now(date)
    amount = _as_money(amount)
    reason = f" for {reason}" if reason else ""

    withdraw = sqlalchemy.text("""insert into transactions (place, name, fund, value, entered, person) values (:place, concat('transferred to ', :target, :reason), :source, (-1*:amount)::numeric, :date, :user);""")
    insert = sqlalchemy.text("""insert into transactions (place, name, fund, value, entered, person) values (:place, concat('transferred from ', :source, :reason), :target, (:amount)::numeric, :date, :user);""")

    (user_id, user_name) = get_person(user)
    withdraw = withdraw.bindparams(source=get_fund_id(source_fund)[0], target=target_fund, amount=amount, user=user_id, date=date, reason=reason, place=place)
    insert = insert.bindparams(source=source_fund, target=get_fund_id(target_fund)[0], amount=amount, user=user_id, date=date, reason=reason, place=place)

    with engine.connect() as conn:
        conn.execute(withdraw)
        conn.execute(insert)
        conn.commit()
    return (query(source_fund), query(target_fund))
    


def budget(fund, amount, source="General income", new_income=False, tithe=False, user=None, date=None, place="Income", multiple=False):
    date = _default_now(date)
    amount = _as_money(amount)
    try:
        (fund_id, fund_name) = get_fund_id(fund)
        (user_id, user_name) = get_person(user)

        if new_income:
            t = sqlalchemy.text("""insert into transactions (name, fund, value, entered, person, place) values (:source, :fund, (:amount)::numeric, :date, :person, :place);""")
            t = t.bindparams(source=source, fund=fund_id, amount=amount, person=user_id, date=date, place=place)
            with engine.connect() as conn:
                conn.execute(t)
                conn.commit()
            new_value = query(fund_name)
        else:
            source_fund = unsorted_tithe if tithe else unsorted_fund
            transfer(source_fund, fund_name, amount, user, date=date, place='Budgeting')
            new_value = query(fund_name)

        if multiple or new_income:
            return f"Added ${amount} to {fund_name}. New value is ${new_value}.\n"
        else:
            return f"Added ${amount} to {fund_name} from {source_fund}. New value is ${new_value}. Remaining {source_fund} is ${query(source_fund)}.\n"
    except Exception as e:
        print(f"Error budgeting {amount} to {fund}")
        return f"There was an issue budgeting ${amount} to {fund}: {e}"


def record_income(source, amount: Decimal, gross_amount: Decimal = None, tithe = True, user = None, date = datetime.datetime.now(), pretaxed = True):
    amount = round(Decimal(amount),2)
    response = f"Income of {amount} processed.\n"
    
    if not gross_amount: gross_amount = Decimal(amount)
    
    if tithe: #If this is tithable income, we split off 10% for the tithe funds
        tithe_amount = round(Decimal(gross_amount)* 10/100)
        amount = round(Decimal(amount) - tithe_amount, 2)
        budget(unsorted_tithe,tithe_amount, source = f"tithe from {source}", new_income=True, user = user, date = date)
        response += f"Tithing {tithe_amount}:\n"
        response += auto_split_income(source = source, amount=tithe_amount, tithe = True, user = user, date = date)
    
    if not pretaxed:
        tax_amount = round(Decimal(gross_amount)*30/100)
        amount = round(Decimal(amount) - tax_amount, 2)
        response += budget(taxfee_fund, tax_amount, source = f"taxes for {source}", new_income=True, user = user, date = date)

    response += f"Portioning out {amount}:\n"
    budget(unsorted_fund,source=source,amount=amount,new_income=True, user = user, date = date)
    response += auto_split_income(source = source, amount=amount, tithe = False, user = user, date = date)
    
    return(response)
    
def monthly_records(fund, month=None, year=None):
    today = datetime.date.today()
    month = month if month is not None else today.month
    year = year if year is not None else today.year
 
    t = sqlalchemy.text("""
select date_trunc('month',entered) as month,
    sum(case when value > 0 then value else 0 end) as income, 
    sum(case when value < 0 then -1*value else 0 end) as expenses 
from transactions 
left join funds on fund = funds.id 
where funds.name ilike :fund and extract(month from entered) = :month and extract(year from entered) = :year
group by date_trunc('month',entered);
""")
    t = t.bindparams(fund=fund, month=month, year=year)
    result = (None, None, None)
    with engine.connect() as conn:
        for month_ts, income, expenses in conn.execute(t):
            result = (month_ts, income, expenses)
    return result


def list_funds(category=None):
    if category:
        t = sqlalchemy.text(
            "select funds.name from funds "
            "left join categories on funds.category = categories.id "
            "where categories.name = :category order by funds.id;"
        ).bindparams(category=category.lower())
    else:
        t = sqlalchemy.text("select name from funds order by id;")
 
    with engine.connect() as conn:
        return [row[0] for row in conn.execute(t)]


def record_gas(location, price: Decimal, gallons: Decimal, mileage: int, date=datetime.datetime.now()):
    date = _default_now(date)
    t = sqlalchemy.text("""insert into gas (miles, gallons, price, location, date) values (:mileage, :gallons, :price, :location, :date);""")
    try:
        t = t.bindparams(mileage=mileage, gallons=gallons, price=price, location=location, date=date)
        with engine.connect() as conn:
            conn.execute(t)
            conn.commit()
        return "Success, "
    except Exception as e:
        print(f"Error recording gas at {location}")
        return f"There was an issue with your gas command: {e}"



def auto_split_income(source, amount, tithe=False, user=None, date=None):
    date = _default_now(date)
    amount = _as_money(amount)
 
    t = sqlalchemy.text("""select fund, monthly_min, excess_percent, already_budgeted from budgeting_progress where tithe = :tithe and (remaining_to_cap > 0 or remaining_to_cap is null) order by case when value < 0 then 1 else 0 end desc, greatest(monthly_min-already_budgeted,0) desc, excess_percent desc nulls last;""")
    t = t.bindparams(tithe=tithe).columns(
        fund=sqlalchemy.Text,
        monthly_min=sqlalchemy.Numeric,
        excess_percent=sqlalchemy.Numeric,
        already_budgeted=sqlalchemy.Numeric)
 
    responses = []
    remaining = amount
 
    try:
        with engine.connect() as conn:
            # First, fill each fund up to its monthly minimum.
            for fund, monthly_min, excess_percent, already_budgeted in conn.execute(t):
                if monthly_min is not None and already_budgeted < monthly_min and remaining > 0:
                    budgeting = min(monthly_min - already_budgeted, remaining)
                    responses.append(budget(fund, source=source, amount=budgeting, new_income=False, user="Admin", date=date, tithe=tithe, multiple=True))
                    remaining -= budgeting
 
            # Then split whatever's left between the remaining funds by percentage.
            discretionary = remaining
            for fund, monthly_min, excess_percent, already_budgeted in conn.execute(t):
                if excess_percent is not None and remaining > 0:
                    budgeting = round(discretionary * excess_percent / 100, 2)
                    responses.append(budget(fund, source=source, amount=budgeting, new_income=False, user=user, date=date, tithe=tithe, multiple=True))
                    remaining -= budgeting
 
        source_fund = unsorted_tithe if tithe else unsorted_fund
        return "".join(responses) + f"Remaining {source_fund} is ${query(source_fund)}\n"
    except Exception as e:
        logger.exception(f"Error auto-splitting income from {source}")
        return f"There was an issue splitting income from {source} across funds: {e}"


    