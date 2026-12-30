import unittest
from datetime import date, timedelta

from core import connect, register_deal, company_key

T = date(2026, 12, 30)


class PortalTest(unittest.TestCase):
    def setUp(self):
        self.con = connect(":memory:")
        self.con.execute("insert into crm_accounts values ('ChemCo plc','mike@x','Negotiation')")

    def test_company_key_ignores_legal_suffix_and_punctuation(self):
        self.assertEqual(company_key("TruckLine Corp."), company_key("Truckline Corporation"))

    def test_first_partner_is_protected_and_second_is_rejected(self):
        self.assertEqual(register_deal(self.con, "SAP", "AutoWerk GmbH", "a@b", 1, T)[0], "approved")
        self.assertEqual(register_deal(self.con, "Accenture", "Autowerk", "a@b", 1, T)[0], "rejected")

    def test_protection_expires(self):
        register_deal(self.con, "SAP", "AutoWerk GmbH", "a@b", 1, T - timedelta(days=91))
        self.assertEqual(register_deal(self.con, "Accenture", "AutoWerk", "a@b", 1, T)[0], "approved")

    def test_existing_crm_opportunity_goes_to_review(self):
        self.assertEqual(register_deal(self.con, "SAP", "Chemco PLC", "a@b", 1, T)[0], "pending")

    def test_same_partner_duplicate(self):
        register_deal(self.con, "SAP", "RetailMax", "a@b", 1, T)
        self.assertEqual(register_deal(self.con, "SAP", "Retail Max Ltd", "a@b", 1, T)[0], "duplicate")


if __name__ == "__main__":
    unittest.main()
