# -*- coding: utf-8 -*-
"""Base repository.

Holds the Odoo environment and nothing else — no business rules. This is the
boundary where the pure-Python Domain meets Odoo.
"""

class BaseRepository:

    def __init__(self, env):
        self.env = env

    @property
    def cr(self):
        return self.env.cr

    def _query_parts(self, model_name, domain):
        """``(from_clause, where_clause, params)`` of ``domain`` on
        ``model_name``, record rules applied, for a raw SQL statement.

        On 14.0 get_sql() returns the (from, where, params) triple.
        """
        model = self.env[model_name]
        model.flush()
        query = model._where_calc(domain)
        model._apply_ir_rules(query, 'read')
        from_clause, where_clause, params = query.get_sql()
        return from_clause, where_clause, list(params)
