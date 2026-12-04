"""Downloadable audit reports."""


def markdown(audit: dict) -> str:
    lines = [f"# Call Audit Report: {audit['call_id']}", "",
             f"- Agent: {audit['agent_id']}", f"- Audited at: {audit['created_at']}",
             f"- Compliance status: **{audit['compliance_status']}**",
             f"- Risk level: **{audit['risk_level']}** (score {audit['risk_score']})", "", "## Violations", ""]
    lines += [f"- [{v['severity']}] {v['rule_id']} {v['category']}, turn {v['turn_index'] + 1}: "
              f"{v['description']}\n  - Evidence (masked): {v['evidence']}" for v in audit["violations"]] or ["None."]
    lines += ["", "## Recommended actions", ""]
    lines += [f"- {a}" for a in audit["recommended_actions"]] or ["None."]
    lines += ["", "## Transcript (masked)", ""]
    lines += [f"{i}. **{t['speaker']}**: {t['text']}" for i, t in enumerate(audit["transcript"], 1)]
    return "\n".join(lines) + "\n"
