from flask import render_template, request
from app.controllers.matching_controller import MatchingController
from app.controllers.roles_controller import AccessControl
from app.models.duplicate_model import DuplicateModel
from app.models.match_models import MatchSettingsModel
from app.models.report_image_model import ReportImageModel


class AiMatchController:
    """Stories 19 and 20: your best matches for each lost report, with a plain-language explanation of why."""

    def __init__(self):
        self.access = AccessControl()
        self.matching = MatchingController()

    def index(self):
        threshold = int(MatchSettingsModel.load()["default_threshold"])
        groups, _ = self.matching.run_matching(threshold)
        mine = [g for g in groups if g["lost"]["user_id"] == self.access.current_user_id()] or groups
        lost_id = request.args.get("lost", type=int)
        group = next((g for g in mine if g["lost"]["raw_id"] == lost_id), None) or \
            next((g for g in mine if g["matches"]), None) or (mine[0] if mine else None)
        rank = max(1, request.args.get("rank", 1, type=int))

        match = group["matches"][min(rank, len(group["matches"])) - 1] if group and group["matches"] else None
        rank = min(rank, len(group["matches"])) if match else 1
        duplicate = None
        if group:
            key = f"LR-{group['lost']['raw_id']}"
            duplicate = key in DuplicateModel.merged_secondaries()
        lost_image = ReportImageModel.first_image_map("lost", [group["lost"]["raw_id"]]).get(group["lost"]["raw_id"]) if group else None
        return render_template("ai_match.html", groups=mine, group=group, match=match, rank=rank, duplicate=duplicate,
                               lost_image=lost_image, threshold=threshold)

    def dismiss(self):
        return self.matching.dismiss()