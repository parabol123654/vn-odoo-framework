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

        Odoo 16 has no SQL object: get_sql() already returns the (from,
        where, params) triple. Do NOT reach for query.where_clause here: on
        16 that is a deprecated property returning a *tuple of clauses*, so
        it would build silently wrong SQL instead of raising.
        """
        model = self.env[model_name]
        model.flush_model()
        query = model._where_calc(domain)
        model._apply_ir_rules(query, 'read')
        from_clause, where_clause, params = query.get_sql()
        return from_clause, where_clause, list(params)
