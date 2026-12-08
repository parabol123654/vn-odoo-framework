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

        Odoo 19 removed _where_calc and _apply_ir_rules: _search() replaces
        them and applies the record rules itself. It also raises AccessError
        when the user cannot read the model at all. 20.0 dropped SQL.code and
        SQL.params; _sql_tuple is what odoo/tools/sql.py documents as
        (code, params, to_flush).
        """
        model = self.env[model_name]
        model.flush_model()
        query = model._search(domain)
        from_code, from_params, _ = query.from_clause._sql_tuple
        where_code, where_params, _ = query.where_clause._sql_tuple
        return (from_code, where_code, list(from_params) + list(where_params))
