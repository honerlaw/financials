"""Actuals on /recurring: each bill's last payment and this month's paid / still due.

All fixtures are fictional. Pure functions use fixed dates (knowledge 004);
route tests freeze the clock and log in inside the frozen block, because
Flask's session cookie is timestamped.
"""

from datetime import date
from decimal import Decimal
import re

from freezegun import freeze_time

from app.bills import _last_payment, detect_recurring_with_rules, month_outlook
from app.merchant_groups import groups_for_detection
from app.models import Account, Institution, Transaction, db
from app.recurring_rules import load_rules
from app.subscriptions import _group_transactions
from tests.test_bills import FakeTxn
from tests.test_same_amount_streams import series

TODAY = date(2026, 6, 13)
FROZEN = '2026-06-13'


# --- _last_payment (pure) ------------------------------------------------------

def test_last_payment_is_the_latest_charge_and_its_date():
    txns = [FakeTxn(date(2026, 4, 10), '90.00'), FakeTxn(date(2026, 5, 10), '97.31'),
            FakeTxn(date(2026, 6, 10), '101.20')]
    assert _last_payment(txns, TODAY) == (date(2026, 6, 10), Decimal('101.20'))


def test_charges_on_the_same_latest_date_are_summed():
    txns = [FakeTxn(date(2026, 5, 10), '50.00'), FakeTxn(date(2026, 6, 10), '60.00'),
            FakeTxn(date(2026, 6, 10), '15.25')]
    assert _last_payment(txns, TODAY) == (date(2026, 6, 10), Decimal('75.25'))


def test_a_newer_refund_is_ignored_and_the_charge_keeps_its_date():
    txns = [FakeTxn(date(2026, 6, 10), '80.00'), FakeTxn(date(2026, 6, 12), '-20.00')]
    assert _last_payment(txns, TODAY) == (date(2026, 6, 10), Decimal('80.00'))


def test_a_refund_on_the_charge_date_does_not_reduce_it():
    """One occurrence per date counts only its positive charges, as the
    estimates do."""
    txns = [FakeTxn(date(2026, 6, 10), '80.00'), FakeTxn(date(2026, 6, 10), '-20.00')]
    assert _last_payment(txns, TODAY) == (date(2026, 6, 10), Decimal('80.00'))


def test_a_row_dated_after_today_is_ignored():
    txns = [FakeTxn(date(2026, 5, 10), '42.00'), FakeTxn(date(2026, 6, 20), '42.00')]
    assert _last_payment(txns, TODAY) == (date(2026, 5, 10), Decimal('42.00'))


def test_no_charge_means_no_last_payment():
    assert _last_payment([FakeTxn(date(2026, 6, 1), '-10.00')], TODAY) == (None, None)


def test_detected_bills_carry_their_last_payment():
    txns = [FakeTxn(date(2026, m, 10), amount, merchant_name='Electric Co')
            for m, amount in [(1, '90.00'), (2, '92.00'), (3, '95.00'),
                              (4, '91.00'), (5, '99.00'), (6, '103.45')]]
    found = detect_recurring_with_rules(_group_transactions(txns), TODAY, [])
    (bill,) = found.bills
    assert (bill['last_paid_date'], bill['last_amount']) == (date(2026, 6, 10),
                                                             Decimal('103.45'))


# --- /recurring ----------------------------------------------------------------

def _seed(app, rows):
    with app.app_context():
        inst = Institution(name='Test Bank', slug='test_bank',
                           access_token='tok', item_id='item-1')
        db.session.add(inst)
        db.session.flush()
        db.session.add(Account(institution_id=inst.id, plaid_account_id='acc-1',
                               name='Checking', mask='9999'))
        for n, r in enumerate(rows):
            db.session.add(Transaction(
                plaid_transaction_id=f'a-{n}', institution_id=inst.id,
                account_id='acc-1', date=r.date, description=r.description,
                merchant_name=r.merchant_name, amount=r.amount,
                category=r.category,
            ))
        db.session.commit()


def _electric():
    """Paid Jun 10 — this month's charge is higher than its estimate."""
    rows = series(10, '95.00', 'Electric Co', range(1, 6), merchant_name='Electric Co')
    return rows + series(10, '118.62', 'Electric Co', [6], merchant_name='Electric Co')


def _water():
    """Last paid May 25 — less than its usual charge — so still due this month."""
    return (series(25, '40.00', 'Water Co', range(1, 5), merchant_name='Water Co')
            + series(25, '37.18', 'Water Co', [5], merchant_name='Water Co'))


def _page(client):
    client.post('/login', data={'password': 'testpass'})
    return client.get('/recurring').get_data(as_text=True)


def _row(html, name, section='id="counted"'):
    table = html.split(section, 1)[1].split('</table>', 1)[0]
    return next(tr for tr in table.split('<tr') if name in tr)


def _card(html):
    return html.split('id="month-bills"', 1)[1].split('</div></div>', 1)[0]


def _money(text):
    return Decimal(text.replace(',', ''))


@freeze_time(FROZEN)
def test_counted_row_shows_the_actual_last_payment(client, app):
    _seed(app, _electric() + _water())
    html = _page(client)
    electric = _row(html, 'Electric Co')
    assert '$118.62' in electric and 'Jun 10, 2026' in electric
    water = _row(html, 'Water Co')
    assert '$37.18' in water and 'May 25, 2026' in water
    assert '>Last paid<' in html.split('id="counted"', 1)[1].split('</thead>', 1)[0]


@freeze_time(FROZEN)
def test_month_card_reports_actual_paid_and_estimated_still_due(client, app):
    _seed(app, _electric() + _water())
    html = _page(client)
    card = _card(html)
    paid = _money(re.search(r'\$([\d,.]+) paid', card).group(1))
    due = _money(re.search(r'~\$([\d,.]+) still due', card).group(1))
    total = _money(re.search(r'~\$([\d,.]+) total', card).group(1))
    assert (paid, due, total) == (Decimal('118.62'), Decimal('40.00'), Decimal('158.62'))
    assert 'actual, Jun 1–13' in card
    assert '1 bill, estimated, by Jun 30' in card
    assert 'Jun 1–30' in card

    # The same figures the daily digest reads, for the same data and day.
    with app.app_context():
        groups, _ = groups_for_detection()
        found = detect_recurring_with_rules(groups, TODAY, load_rules(db.session))
        outlook = month_outlook(found.bills, TODAY)
    assert (paid, due) == (outlook.paid_total, outlook.due_total)
    assert total == outlook.paid_total + outlook.due_total


@freeze_time(FROZEN)
def test_month_card_says_when_nothing_is_still_due(client, app):
    _seed(app, _electric())
    card = _card(_page(client))
    assert '$118.62 paid' in card
    assert 'Nothing still due' in card and 'by Jun 30' in card
    assert 'still due ·' not in card
    assert '~$118.62 total' in card


@freeze_time(FROZEN)
def test_not_counted_rows_show_their_last_payment_too(client, app):
    transfer = [series(1, amount, 'Savings Transfer', [m],
                       merchant_name='Savings Transfer', category='TRANSFER_OUT')[0]
                for m, amount in [(1, '200.00'), (2, '200.00'), (3, '200.00'),
                                  (4, '200.00'), (5, '200.00'), (6, '215.40')]]
    _seed(app, _electric() + transfer)
    html = _page(client)
    transfer = _row(html, 'Savings Transfer', section='id="not-counted"')
    assert '$215.40' in transfer and 'Jun 01, 2026' in transfer
    # Its charge is not a counted bill, so it is not in this month's paid.
    assert '$118.62 paid' in _card(html)


@freeze_time(FROZEN)
def test_no_counted_expenses_means_no_month_card(client, app):
    html = _page(client)
    assert 'id="month-bills"' not in html
    assert 'Bills this month' not in html


@freeze_time(FROZEN)
def test_month_card_says_so_when_no_counted_bill_falls_in_the_month(client, app):
    """A quarterly bill last charged in April is not due until July: no zeros,
    the card says the month has no counted bills, as the daily text does."""
    _seed(app, series(15, '300.00', 'Insurance Co', [1, 4], year=2026,
                      merchant_name='Insurance Co')
          + series(15, '300.00', 'Insurance Co', [7, 10], year=2025,
                   merchant_name='Insurance Co'))
    html = _page(client)
    assert 'Insurance Co' in _row(html, 'Insurance Co')
    card = _card(html)
    assert 'No counted bills fall in Jun 1–30' in card
    assert 'paid' not in card and 'still due' not in card.lower()
