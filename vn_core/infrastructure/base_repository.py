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

        Odoo 17's Query exposes SQL objects (.code/.params) rather than the
        (sql, params) string pairs the pre-17 get_sql() returned.
        """
        model = self.env[model_name]
        model.flush_model()
        query = model._where_calc(domain)
        model._apply_ir_rules(query, 'read')
        from_sql, where_sql = query.from_clause, query.where_clause
        return (from_sql.code, where_sql.code,
                list(from_sql.params) + list(where_sql.params))
