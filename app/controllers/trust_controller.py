from flask import render_template, abort, redirect, url_for
from app.controllers.roles_controller import AccessControl
from app.controllers.trust_service import TrustService
from app.database import Database
from app.models.user_model import UserModel


class TrustController:
    """Sprint 4 - trust score (story 1.5): your own profile and a limited view for people you deal with."""

    def __init__(self):
        self.access = AccessControl()

    def _shares_a_claim(self, me, other):
        row = Database.fetch_one(
            "SELECT cl.id FROM ownership_claims cl JOIN found_reports f ON f.id = cl.found_report_id "
            "WHERE (cl.user_id = %s AND f.user_id = %s) OR (cl.user_id = %s AND f.user_id = %s) LIMIT 1",
            (me, other, other, me))
        return row is not None

    def _render(self, user, own):
        score = user["trust_score"]
        return render_template("profile.html", person=user, own=own, score=score, level=TrustService.level(score),
                               summary=TrustService.summary(user["id"]),
                               events=TrustService.events(user["id"]) if own or self.access.current_role() in ("staff", "admin") else [],
                               base=TrustService.BASE, points=TrustService.POINTS, labels=TrustService.LABELS)

    def profile(self):
        return self._render(UserModel.find(self.access.current_user_id()), own=True)

    def user_trust(self, user_id):
        me = self.access.current_user_id()
        if user_id == me:
            return redirect(url_for("trust.profile"))
        user = UserModel.find(user_id)
        if not user:
            abort(404)
        if self.access.current_role() not in ("staff", "admin") and not self._shares_a_claim(me, user_id):
            abort(403)                      # only people dealing with each other (or staff) can see it
        return self._render(user, own=False)
