from app.database import Database


def potential_owners(user_id, found_id=None):
    """Lost reports that match this finder's items. Private descriptions are deliberately left out."""
    sql = ("SELECT f.id AS found_id, u.name, l.category, l.location, l.lost_at, m.total "
           "FROM match_results m JOIN found_reports f ON f.id = m.found_report_id "
           "JOIN lost_reports l ON l.id = m.lost_report_id JOIN users u ON u.id = l.user_id "
           "WHERE f.user_id = %s AND m.total >= 40 AND l.status = 'open' AND l.removed = 0 ")
    args = [user_id]
    if found_id:
        sql += "AND f.id = %s "
        args.append(found_id)
    return Database.fetch_all(sql + "ORDER BY m.total DESC LIMIT 10", tuple(args))