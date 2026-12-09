"""The public website's content and the separate admin login that edits it.

Nothing here touches the ERP's ``users`` table, roles or tokens: website admins are their own
accounts (``site_admins``) with their own token type, so an ERP login cannot edit the website and a
website admin cannot reach the ERP.
"""
