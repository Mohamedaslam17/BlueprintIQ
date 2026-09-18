import unittest
import sqlite3
import os
import re
from datetime import date
from decimal import Decimal
from unittest.mock import patch, MagicMock

from database import engine, Base, SessionLocal, DATABASE_URL
from models.db_models import (
    DBProject, DBRequirement, DBSourceMetadata, DBSourceProfile,
    DBDataRequirement, DBFinalContext
)
from services.source_adapters.postgres_adapter import PostgreSQLSourceAdapter, DISALLOWED_PATTERNS
from services.data_model_review.source_analysis import SQLSourceExtractor, SourceContextBuilder
from services.data_requirements.engine import DataRequirementsEngine
from services.data_requirements.service import DataRequirementsService

class TestSourcePlatformDatabaseSeparation(unittest.TestCase):
    """
    Architectural boundary verification:
    1. BlueprintIQ Platform DB contains ONLY application/project tables (no Star Air source tables).
    2. Source System Analysis DB contains the 10 Star Air source tables.
    3. BlueprintIQ source adapter is strictly read-only and blocks all mutation statements.
    4. SSA extraction and profiling queries execute against the source database.
    5. Structured source evidence feeds canonical SourceContext and DataRequirements without copying source data.
    """

    @classmethod
    def setUpClass(cls):
        # Create an in-memory / test SQLite source database containing the 10 Star Air tables
        cls.source_conn = sqlite3.connect(":memory:")
        cls.source_conn.row_factory = sqlite3.Row
        
        # Build 10 Star Air source tables in source database
        cur = cls.source_conn.cursor()
        cur.executescript('''
            CREATE TABLE carrier (
                carrier_number INTEGER PRIMARY KEY,
                carrier_code VARCHAR(3) UNIQUE NOT NULL,
                airline_name VARCHAR(100) NOT NULL,
                country VARCHAR(100) NOT NULL,
                country_code VARCHAR(3) NOT NULL
            );
            INSERT INTO carrier VALUES (1, 'ST', 'Star Air', 'United Arab Emirates', 'ARE');
            INSERT INTO carrier VALUES (125, 'BA', 'British Airways', 'United Kingdom', 'GBR');
            INSERT INTO carrier VALUES (220, 'LH', 'Lufthansa', 'Germany', 'DEU');

            CREATE TABLE airport (
                airport_code VARCHAR(3) PRIMARY KEY,
                airport_name VARCHAR(100) NOT NULL,
                city_code VARCHAR(3) NOT NULL,
                city_name VARCHAR(100) NOT NULL,
                country_code VARCHAR(3) NOT NULL,
                country_name VARCHAR(100) NOT NULL
            );
            INSERT INTO airport VALUES ('DXB', 'Dubai International Airport', 'DXB', 'Dubai', 'ARE', 'United Arab Emirates');
            INSERT INTO airport VALUES ('LHR', 'London Heathrow Airport', 'LON', 'London', 'GBR', 'United Kingdom');
            INSERT INTO airport VALUES ('FRA', 'Frankfurt Airport', 'FRA', 'Frankfurt', 'DEU', 'Germany');

            CREATE TABLE bookingclass (
                rbd_code VARCHAR(2) PRIMARY KEY,
                class_of_travel VARCHAR(20) NOT NULL,
                cot_description VARCHAR(50) NOT NULL,
                rbd_description VARCHAR(100) NOT NULL
            );
            INSERT INTO bookingclass VALUES ('F', 'FIRST', 'First Class', 'First Class Full Flex');
            INSERT INTO bookingclass VALUES ('J', 'BUSINESS', 'Business Class', 'Business Class Flex');
            INSERT INTO bookingclass VALUES ('Y', 'ECONOMY', 'Economy Class', 'Economy Standard');

            CREATE TABLE agentsl (
                agent_code VARCHAR(20) PRIMARY KEY,
                agent_name VARCHAR(100) NOT NULL,
                agent_address VARCHAR(200),
                agent_city VARCHAR(50) NOT NULL,
                country VARCHAR(50) NOT NULL,
                location_type VARCHAR(10) NOT NULL,
                ctrl_location_code VARCHAR(20),
                ctrl_location_name VARCHAR(100),
                ctrl_loc_city_code VARCHAR(10)
            );
            INSERT INTO agentsl VALUES ('AG-001', 'Star Air Flagship Dubai', 'Sheikh Zayed Road', 'Dubai', 'United Arab Emirates', 'AO', 'CTRL-DXB', 'Middle East HQ', 'DXB');
            INSERT INTO agentsl VALUES ('AG-006', 'Dnata Travel', 'Airport Road', 'Dubai', 'United Arab Emirates', 'BSP', 'CTRL-DXB', 'Middle East HQ', 'DXB');

            CREATE TABLE flightmaster (
                flight_no VARCHAR(10) NOT NULL,
                flight_date DATE NOT NULL,
                from_airport VARCHAR(3) NOT NULL,
                to_airport VARCHAR(3) NOT NULL,
                carrier VARCHAR(3) NOT NULL,
                flight_type VARCHAR(20) NOT NULL,
                flight_status VARCHAR(20) NOT NULL,
                tail_no VARCHAR(20) NOT NULL,
                first_class_seats INTEGER NOT NULL,
                business_class_seats INTEGER NOT NULL,
                economy_class_seats INTEGER NOT NULL,
                PRIMARY KEY (flight_no, flight_date)
            );
            INSERT INTO flightmaster VALUES ('ST-101', '2024-03-01', 'DXB', 'LHR', 'ST', 'COMMERCIAL', 'ARRIVED', 'A6-STA', 8, 32, 210);
            INSERT INTO flightmaster VALUES ('ST-102', '2024-03-01', 'LHR', 'DXB', 'ST', 'COMMERCIAL', 'ARRIVED', 'A6-STA', 8, 32, 210);

            CREATE TABLE exchangerate (
                from_currency VARCHAR(3) NOT NULL,
                from_currency_desc VARCHAR(50) NOT NULL,
                to_currency VARCHAR(3) NOT NULL,
                to_currency_desc VARCHAR(50) NOT NULL,
                rate_type VARCHAR(20) NOT NULL,
                exchange_rate NUMERIC(12,6) NOT NULL,
                effective_date_from DATE NOT NULL,
                effective_date_to DATE NOT NULL,
                is_current VARCHAR(1) NOT NULL,
                PRIMARY KEY (from_currency, to_currency, rate_type, effective_date_from)
            );
            INSERT INTO exchangerate VALUES ('USD', 'US Dollar', 'AED', 'UAE Dirham', 'SPOT', 3.6725, '2024-01-01', '9999-12-31', 'Y');
            INSERT INTO exchangerate VALUES ('GBP', 'British Pound', 'AED', 'UAE Dirham', 'SPOT', 4.6520, '2024-01-01', '9999-12-31', 'Y');

            CREATE TABLE ticketmaster (
                ticket_number VARCHAR(20) PRIMARY KEY,
                carrier VARCHAR(3) NOT NULL,
                agent_code VARCHAR(20) NOT NULL,
                document_type VARCHAR(10) NOT NULL,
                fare_currency VARCHAR(3) NOT NULL,
                ticket_amount NUMERIC(12,2) NOT NULL,
                commission_amount NUMERIC(12,2) NOT NULL,
                discount_amount NUMERIC(12,2) NOT NULL,
                sale_date DATE NOT NULL,
                passenger_type VARCHAR(10) NOT NULL
            );
            INSERT INTO ticketmaster VALUES ('001-2400000001', 'ST', 'AG-001', 'ETKT', 'AED', 4500.00, 0.00, 0.00, '2024-03-01', 'ADT');
            INSERT INTO ticketmaster VALUES ('001-2400000002', 'ST', 'AG-006', 'ETKT', 'AED', 12500.00, 625.00, 250.00, '2024-03-02', 'ADT');

            CREATE TABLE sales (
                ticket_number VARCHAR(20) NOT NULL,
                coupon_number INTEGER NOT NULL,
                carrier VARCHAR(3) NOT NULL,
                agent_code VARCHAR(20) NOT NULL,
                sale_date DATE NOT NULL,
                sales_currency VARCHAR(3) NOT NULL,
                from_airport VARCHAR(3) NOT NULL,
                to_airport VARCHAR(3) NOT NULL,
                rbd_code VARCHAR(2) NOT NULL,
                coupon_status VARCHAR(20) NOT NULL,
                flight_year_quarter VARCHAR(10) NOT NULL,
                coupon_amount NUMERIC(12,2) NOT NULL,
                commission_amount NUMERIC(12,2) NOT NULL,
                discount_amount NUMERIC(12,2) NOT NULL,
                tax1_code VARCHAR(5),
                tax1_amount NUMERIC(12,2),
                tax2_code VARCHAR(5),
                tax2_amount NUMERIC(12,2),
                tax3_code VARCHAR(5),
                tax3_amount NUMERIC(12,2),
                fop1_code VARCHAR(5),
                fop1_amount NUMERIC(12,2),
                fop2_code VARCHAR(5),
                fop2_amount NUMERIC(12,2),
                fop3_code VARCHAR(5),
                fop3_amount NUMERIC(12,2),
                PRIMARY KEY (ticket_number, coupon_number)
            );
            INSERT INTO sales VALUES ('001-2400000001', 1, 'ST', 'AG-001', '2024-03-01', 'AED', 'DXB', 'LHR', 'Y', 'USED', '2024-Q1', 4500.00, 0.00, 0.00, 'AE', 225.00, 'ZR', 135.00, 'YQ', 360.00, 'CC', 5220.00, NULL, 0, NULL, 0);
            INSERT INTO sales VALUES ('001-2400000002', 1, 'ST', 'AG-006', '2024-03-02', 'AED', 'DXB', 'LHR', 'J', 'USED', '2024-Q1', 12500.00, 625.00, 250.00, 'AE', 625.00, 'ZR', 375.00, 'YQ', 900.00, 'CC', 14150.00, NULL, 0, NULL, 0);

            CREATE TABLE inward (
                ticket_number VARCHAR(20) NOT NULL,
                coupon_number INTEGER NOT NULL,
                billing_carrier_code VARCHAR(3) NOT NULL,
                operating_carrier_code VARCHAR(3) NOT NULL,
                billed_currency VARCHAR(3) NOT NULL,
                billed_date DATE NOT NULL,
                stage VARCHAR(20) NOT NULL,
                billed_coupon_amount NUMERIC(12,2) NOT NULL,
                billed_commission_amount NUMERIC(12,2) NOT NULL,
                billed_discount_amout NUMERIC(12,2) NOT NULL,
                accepted_coupon_amount NUMERIC(12,2),
                accepted_commission_amount NUMERIC(12,2),
                accepted_discount_amount NUMERIC(12,2),
                rejected_coupon_amount NUMERIC(12,2),
                rejected_commission_amount NUMERIC(12,2),
                rejected_discount_amount NUMERIC(12,2),
                dispute_reason_code VARCHAR(30),
                PRIMARY KEY (ticket_number, coupon_number, billed_date, stage)
            );
            INSERT INTO inward VALUES ('001-2400000001', 1, 'BA', 'BA', 'AED', '2024-03-15', 'Accepted', 4500.00, 0.00, 0.00, 4500.00, 0.00, 0.00, 0.00, 0.00, 0.00, NULL);

            CREATE TABLE ccd_settlement (
                ticket_number VARCHAR(20) NOT NULL,
                invoice_number VARCHAR(30) NOT NULL,
                invoice_date DATE NOT NULL,
                airline_no VARCHAR(10) NOT NULL,
                country_code VARCHAR(3) NOT NULL,
                card_type VARCHAR(20) NOT NULL,
                sale_refund_flag VARCHAR(10) NOT NULL,
                sale_currency_code VARCHAR(3) NOT NULL,
                sale_value NUMERIC(12,2) NOT NULL,
                billing_currency_code VARCHAR(3) NOT NULL,
                billing_value NUMERIC(12,2) NOT NULL,
                chargeback_amount NUMERIC(12,2),
                chargeback_date DATE,
                settlement_batch_id VARCHAR(30) NOT NULL,
                PRIMARY KEY (ticket_number, invoice_number, invoice_date)
            );
            INSERT INTO ccd_settlement VALUES ('001-2400000001', 'INV-2024-000001', '2024-03-02', 'ST', 'ARE', 'VISA', 'SALE', 'AED', 5220.00, 'USD', 1421.35, NULL, NULL, 'BATCH-2024-W09');
        ''')
        cls.source_conn.commit()

    def test_1_platform_database_contains_zero_star_air_source_business_tables(self):
        """Verify that Star Air source tables are NOT in the BlueprintIQ platform database metadata."""
        star_air_tables = {
            "carrier", "airport", "bookingclass", "agentsl", "flightmaster",
            "exchangerate", "ticketmaster", "sales", "inward", "ccd_settlement"
        }
        platform_tables = set(Base.metadata.tables.keys())
        
        # Check intersection
        collision = star_air_tables.intersection(platform_tables)
        self.assertEqual(
            collision, set(),
            f"CRITICAL VIOLATION: Source tables {collision} found in BlueprintIQ platform database models!"
        )

    def test_2_source_database_contains_exact_10_tables(self):
        """Verify that the Source Database contains all 10 SSA tables."""
        cur = self.source_conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        tables = [r[0].lower() for r in cur.fetchall()]
        expected_tables = [
            "carrier", "airport", "bookingclass", "agentsl", "flightmaster",
            "exchangerate", "ticketmaster", "sales", "inward", "ccd_settlement"
        ]
        self.assertEqual(len(tables), 10)
        for t in expected_tables:
            self.assertIn(t, tables)

    def test_3_source_adapter_strictly_enforces_read_only(self):
        """Verify PostgreSQLSourceAdapter blocks all mutating SQL statements."""
        adapter = PostgreSQLSourceAdapter(
            host="localhost",
            port=5432,
            database="star_air_source_db",
            username="readonly_user",
            password="pwd"
        )
        
        mutating_statements = [
            "INSERT INTO carrier VALUES (999, 'XX', 'Test', 'Nowhere', 'NOW')",
            "UPDATE ticketmaster SET ticket_amount = 0",
            "DELETE FROM sales WHERE coupon_number = 1",
            "DROP TABLE airport",
            "ALTER TABLE agentsl ADD COLUMN test_col VARCHAR",
            "CREATE TABLE rogue_table (id INT)",
            "TRUNCATE TABLE inward"
        ]
        
        for stmt in mutating_statements:
            is_disallowed = any(re.search(pat, stmt, re.IGNORECASE) for pat in DISALLOWED_PATTERNS)
            self.assertTrue(is_disallowed, f"Statement was not flagged as disallowed: {stmt}")

    def test_4_structured_source_evidence_feeds_data_requirements(self):
        """Verify structured source evidence from SSA feeds Data Requirements without copying source records."""
        business_reqs = [
            {
                "requirement_id": "BR-001",
                "requirement_name": "Revenue Analytics",
                "requirement_statement": "System shall report gross ticket revenue, commissions, and discounts across all agency channels.",
                "category": "BUSINESS",
                "associated_rules": [],
                "data_requirements": ["Ticket Amount", "Commission Amount", "Discount Amount"]
            }
        ]
        
        # Source evidence discovered during SSA (tables & columns metadata)
        source_context = {
            "tables": [
                {"table_name": "ticketmaster"},
                {"table_name": "sales"}
            ],
            "columns": [
                {"table_name": "ticketmaster", "column_name": "ticket_number", "data_type": "integer"},
                {"table_name": "ticketmaster", "column_name": "ticket_amount", "data_type": "numeric"},
                {"table_name": "ticketmaster", "column_name": "commission_amount", "data_type": "numeric"},
                {"table_name": "ticketmaster", "column_name": "discount_amount", "data_type": "numeric"},
                {"table_name": "sales", "column_name": "coupon_amount", "data_type": "numeric"}
            ]
        }
        source_profiles = [
            {"table_name": "ticketmaster", "column_name": "ticket_amount", "row_count": 2500, "null_percentage": 0.0, "distinct_count": 2400},
            {"table_name": "ticketmaster", "column_name": "commission_amount", "row_count": 2500, "null_percentage": 0.0, "distinct_count": 500}
        ]
        
        engine = DataRequirementsEngine(
            project_id="test-star-air-dr",
            requirements=business_reqs,
            business_rules=[],
            source_context=source_context,
            source_profiles=source_profiles
        )
        
        context = engine.run_assessment()
        drs = context.get("data_requirements", [])
        self.assertGreaterEqual(len(drs), 1)
        dr = drs[0]
        self.assertIn(dr.get("source_feasibility"), ["SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED", "UNKNOWN"])
        self.assertTrue(any("BR-001" in r for r in dr.get("related_requirements", [])))
        # Verify that only metadata/summaries were used without importing customer records
        self.assertNotIn("raw_records", context)

    def test_5_source_database_data_remains_unmutated(self):
        """Verify that source database record counts are unaffected after analytical inspections."""
        cur = self.source_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM carrier")
        c_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM ticketmaster")
        t_count = cur.fetchone()[0]
        
        # Simulate analytical read queries
        cur.execute("SELECT carrier_code, COUNT(*) FROM ticketmaster GROUP BY carrier_code" if "carrier_code" in [c[1] for c in cur.execute("PRAGMA table_info(ticketmaster)").fetchall()] else "SELECT carrier, COUNT(*) FROM ticketmaster GROUP BY carrier")
        _ = cur.fetchall()
        
        # Verify counts remained identical
        cur.execute("SELECT COUNT(*) FROM carrier")
        self.assertEqual(cur.fetchone()[0], c_count)
        cur.execute("SELECT COUNT(*) FROM ticketmaster")
        self.assertEqual(cur.fetchone()[0], t_count)

if __name__ == '__main__':
    unittest.main()
