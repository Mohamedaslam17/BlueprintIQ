import unittest
from services.source_adapters.postgres_adapter import (
    PostgreSQLSourceAdapter, classify_column_type
)
from services.data_model_review.table_ssa_service import (
    TableLevelSSAService, TableClassificationService
)

class TestSSATableAndColumnProfiling(unittest.TestCase):

    def test_classify_column_types(self):
        self.assertEqual(classify_column_type('varchar(255)'), 'TEXT')
        self.assertEqual(classify_column_type('text'), 'TEXT')
        self.assertEqual(classify_column_type('character varying'), 'TEXT')
        self.assertEqual(classify_column_type('integer'), 'INTEGER')
        self.assertEqual(classify_column_type('bigint'), 'INTEGER')
        self.assertEqual(classify_column_type('serial'), 'INTEGER')
        self.assertEqual(classify_column_type('numeric(10,2)'), 'NUMERIC')
        self.assertEqual(classify_column_type('decimal'), 'NUMERIC')
        self.assertEqual(classify_column_type('double precision'), 'NUMERIC')
        self.assertEqual(classify_column_type('date'), 'DATE')
        self.assertEqual(classify_column_type('timestamp with time zone'), 'TIMESTAMP')
        self.assertEqual(classify_column_type('timestamptz'), 'TIMESTAMP')
        self.assertEqual(classify_column_type('boolean'), 'BOOLEAN')
        self.assertEqual(classify_column_type('jsonb'), 'OTHER')
        self.assertEqual(classify_column_type('bytea'), 'OTHER')

    def test_table_level_ssa_15_dimensions(self):
        table_meta = {
            'table_name': 'dim_customers',
            'schema_name': 'public',
            'row_count': 1500,
            'primary_keys': ['customer_id'],
            'foreign_keys': [],
            'unique_constraints': [{'columns': ['email'], 'constraint_name': 'uq_cust_email'}],
            'duplicates': {'status': 'PROFILED', 'count': 0, 'pk_columns': ['customer_id']}
        }
        
        columns_profile = [
            {
                'column_name': 'customer_id',
                'data_type': 'integer',
                'type_category': 'INTEGER',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 0,
                'null_percentage': 0.0,
                'distinct_count': 1500,
                'min_value': 1,
                'max_value': 1500,
                'is_primary_key': True,
                'is_foreign_key': False,
                'is_nullable': False
            },
            {
                'column_name': 'customer_name',
                'data_type': 'varchar(100)',
                'type_category': 'TEXT',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 0,
                'null_percentage': 0.0,
                'distinct_count': 1480,
                'min_length': 3,
                'max_length': 45,
                'is_primary_key': False,
                'is_foreign_key': False,
                'is_nullable': False
            },
            {
                'column_name': 'email',
                'data_type': 'varchar(255)',
                'type_category': 'TEXT',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 0,
                'null_percentage': 0.0,
                'distinct_count': 1500,
                'min_length': 10,
                'max_length': 50,
                'is_primary_key': False,
                'is_foreign_key': False,
                'is_nullable': False
            },
            {
                'column_name': 'country',
                'data_type': 'varchar(50)',
                'type_category': 'TEXT',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 10,
                'null_percentage': 0.67,
                'distinct_count': 25,
                'min_length': 2,
                'max_length': 30,
                'is_primary_key': False,
                'is_foreign_key': False,
                'is_nullable': True
            },
            {
                'column_name': 'city',
                'data_type': 'varchar(50)',
                'type_category': 'TEXT',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 5,
                'null_percentage': 0.33,
                'distinct_count': 120,
                'min_length': 3,
                'max_length': 30,
                'is_primary_key': False,
                'is_foreign_key': False,
                'is_nullable': True
            },
            {
                'column_name': 'updated_at',
                'data_type': 'timestamp',
                'type_category': 'TIMESTAMP',
                'status': 'PROFILED',
                'record_count': 1500,
                'null_count': 0,
                'null_percentage': 0.0,
                'distinct_count': 1400,
                'min_value': '2023-01-01T00:00:00',
                'max_value': '2023-12-31T23:59:59',
                'is_primary_key': False,
                'is_foreign_key': False,
                'is_nullable': False
            }
        ]

        relationships = []
        res = TableLevelSSAService.analyze_table(
            table_meta=table_meta,
            columns_profile=columns_profile,
            all_relationships=relationships
        )

        # 1. Primary Key
        self.assertEqual(res['primary_key']['status'], 'OBSERVED')
        self.assertEqual(res['primary_key']['columns'], ['customer_id'])

        # 2. Foreign Keys
        self.assertIsInstance(res['foreign_keys'], list)

        # 3. Unique Keys
        self.assertTrue(len(res['unique_keys']) >= 1)
        self.assertTrue(any(u['status'] == 'AUTHORITATIVE_UNIQUE_KEY' for u in res['unique_keys']))

        # 4. Key Dimension
        self.assertEqual(res['key_dimension']['is_key_dimension'], 'YES')

        # 5. Key Metric
        self.assertIn(res['key_metric']['is_key_metric'], ['NO', 'YES'])

        # 6. Is History
        self.assertIn('is_history', res['is_history'])

        # 7. SCD Type
        self.assertEqual(res['scd_type']['scd_type'], 'TYPE 1')

        # 8. Hierarchy
        self.assertIn('Country', res['hierarchy']['hierarchy_path'])
        self.assertIn('City', res['hierarchy']['hierarchy_path'])

        # 9. Delta Column
        self.assertEqual(res['delta_column']['delta_column'], 'updated_at')
        self.assertTrue(res['delta_column']['is_present'])

        # 10. Associated Attributes
        self.assertTrue(len(res['associated_attributes']) >= 3)

        # 11. Duplicates
        self.assertEqual(res['duplicates']['status'], 'PROFILED')
        self.assertEqual(res['duplicates']['duplicate_count'], 0)

        # 12. Total Row Count
        self.assertEqual(res['total_row_count']['total_rows'], 1500)
        self.assertEqual(res['total_row_count']['count_type'], 'EXACT')

        # 13. Granularity
        self.assertIn('One row per', res['granularity']['statement'])
        self.assertEqual(res['granularity']['status'], 'ESTABLISHED')

        # 14. Evidence Classifications
        self.assertIn('primary_key', res['evidence_classifications'])
        self.assertEqual(res['evidence_classifications']['primary_key'], 'OBSERVED')
        self.assertEqual(res['evidence_classifications']['duplicates'], 'PROFILED')
        self.assertEqual(res['evidence_classifications']['scd_type'], 'INFERRED')

        # 15. Classification
        self.assertEqual(res['classification']['recommended_classification'], 'MASTER')

    def test_scd_type_2_inference(self):
        columns_profile = [
            {'column_name': 'emp_id', 'data_type': 'int', 'type_category': 'INTEGER', 'is_primary_key': True},
            {'column_name': 'emp_name', 'data_type': 'text', 'type_category': 'TEXT'},
            {'column_name': 'effective_start_date', 'data_type': 'date', 'type_category': 'DATE'},
            {'column_name': 'effective_end_date', 'data_type': 'date', 'type_category': 'DATE'},
            {'column_name': 'is_current', 'data_type': 'boolean', 'type_category': 'BOOLEAN'}
        ]
        hist = TableLevelSSAService._check_historical_records(columns_profile, 100, ['emp_id'])
        self.assertEqual(hist['is_history'], 'YES')
        scd = TableLevelSSAService._check_scd_type('dim_employee', 'MASTER', columns_profile, hist)
        self.assertEqual(scd['scd_type'], 'TYPE 2')

    def test_scd_type_3_inference(self):
        columns_profile = [
            {'column_name': 'customer_id', 'data_type': 'int', 'type_category': 'INTEGER', 'is_primary_key': True},
            {'column_name': 'current_city', 'data_type': 'text', 'type_category': 'TEXT'},
            {'column_name': 'previous_city', 'data_type': 'text', 'type_category': 'TEXT'}
        ]
        hist = TableLevelSSAService._check_historical_records(columns_profile, 100, ['customer_id'])
        scd = TableLevelSSAService._check_scd_type('dim_customer', 'MASTER', columns_profile, hist)
        self.assertEqual(scd['scd_type'], 'TYPE 3')

    def test_scd_not_applicable_for_transactions(self):
        columns_profile = [
            {'column_name': 'order_id', 'data_type': 'int', 'type_category': 'INTEGER', 'is_primary_key': True},
            {'column_name': 'order_date', 'data_type': 'date', 'type_category': 'DATE'},
            {'column_name': 'total_amount', 'data_type': 'numeric', 'type_category': 'NUMERIC'}
        ]
        hist = TableLevelSSAService._check_historical_records(columns_profile, 100, ['order_id'])
        scd = TableLevelSSAService._check_scd_type('fact_orders', 'TRANSACTION', columns_profile, hist)
        self.assertEqual(scd['scd_type'], 'NOT APPLICABLE')

    def test_hierarchy_self_referential(self):
        columns_profile = [
            {'column_name': 'emp_id', 'data_type': 'int', 'type_category': 'INTEGER', 'is_primary_key': True},
            {'column_name': 'manager_id', 'data_type': 'int', 'type_category': 'INTEGER'},
            {'column_name': 'name', 'data_type': 'text', 'type_category': 'TEXT'}
        ]
        fks = [{'column_name': 'manager_id', 'foreign_table': 'employees', 'foreign_column': 'emp_id'}]
        h = TableLevelSSAService._check_hierarchy('employees', columns_profile, fks, [])
        self.assertIn('Self-Referential', h['hierarchy_path'])
        self.assertEqual(h['hierarchy_type'], 'PARENT_CHILD_RECURSIVE')

    def test_missing_pk_duplicates_unable_to_determine(self):
        table_meta = {
            'table_name': 'stage_log',
            'schema_name': 'public',
            'row_count': 500,
            'primary_keys': [],
            'foreign_keys': []
        }
        columns_profile = [
            {'column_name': 'msg', 'data_type': 'text', 'type_category': 'TEXT', 'is_primary_key': False}
        ]
        res = TableLevelSSAService.analyze_table(table_meta, columns_profile, [])
        self.assertEqual(res['primary_key']['status'], 'MISSING')
        self.assertEqual(res['duplicates']['status'], 'UNABLE_TO_DETERMINE')
        self.assertEqual(res['granularity']['status'], 'AMBIGUOUS')

if __name__ == '__main__':
    unittest.main()
