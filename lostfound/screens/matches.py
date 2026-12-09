"""
Screen 8 — Possible Matches.   Owner: Raul Karki

Pick one of YOUR active reports and see reports of the opposite kind
(lost <-> found) that might be the same item, best match first.
The score comes from data.match_score().

"This is mine!" opens a claim (dialogs.claim_dialog) that staff must approve,
so nobody can close a report just by pressing a button.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from .. import db
from ..data import describe_distance, distance_m
from ..dialogs import claim_dialog
from ..state import current_user, matches_for, my_reports
from ..ui import empty_state, page_title, report_map, thumbnail


def score_label(score: int) -> str:
    if score >= 80:
        return "🟢 Strong match"
    if score >= 60:
        return "🟡 Good match"
    return "🟠 Possible match"


def render() -> None:
    page_title("Possible Matches")

    active = [r for r in my_reports() if r.is_open]
    if not active:
        empty_state("🔀", "Nothing to match yet", "Report a lost or found item first.")
        return

    # Which of my reports are we matching? Start with the one we came from, if any.
    ids = [r.id for r in active]
    names = {r.id: f"{r.kind}: {r.name}" for r in active}
    start = ids.index(st.session_state.selected_id) if st.session_state.selected_id in ids else 0
    chosen_id = st.selectbox("Your report", ids, index=start, format_func=names.get)
    mine = next(r for r in active if r.id == chosen_id)

    matches = matches_for(mine)
    st.markdown(f"**{len(matches)} possible match{'es' if len(matches) != 1 else ''}**")
    if not matches:
        empty_state("🕵️", "No matches yet", "We'll keep checking as new reports come in.")

    for number, (other, score) in enumerate(matches):
        with st.container(border=True):
            st.markdown(
                f"""<div class="lf-card">
                      {thumbnail(other)}
                      <div style="flex:1">
                        <p class="lf-title">{escape(other.name)}</p>
                        <p class="lf-meta">📍 {escape(other.where)} · 📅 {other.when:%b %d}</p>
                        <p class="lf-meta">{other.kind} by {escape(other.owner)}</p>
                      </div>
                    </div>""",
                unsafe_allow_html=True,
            )
            st.progress(score, text=f"{score_label(score)} · {score}%")
            st.write(other.description)
            if mine.coords and other.coords:
                apart = describe_distance(distance_m(mine.coords, other.coords))
                exact = "exact pins" if mine.has_pin and other.has_pin else "building locations"
                with st.expander(f"🗺️ {apart} ({exact})"):
                    report_map([mine, other], zoom=17)
                    st.caption("🔴 Lost   🔵 Found")
            yes, no = st.columns(2)
            if mine.kind == "Lost":
                # A claim goes to staff for checking; it doesn't close anything by itself.
                pending = db.claims(status="Pending", claimer=current_user()["email"],
                                    report_id=other.id)
                if pending:
                    yes.markdown("⏳ **Claim under review**")
                elif yes.button("🙋 This is mine!", key=f"yes-{other.id}", type="primary"):
                    claim_dialog(other, lost_report_id=mine.id)
            else:
                yes.caption("The owner can claim this. Please turn the item in at the "
                            "Lost & Found office.")
            if no.button("Not a match", key=f"no-{other.id}"):
                db.hide_match(current_user()["email"], mine.id, other.id)
                st.toast("Hidden. We won't suggest that one again.", icon="👍")
                st.rerun()

    st.markdown('<p class="lf-footer">Scores are based on category, building, date and shared '
                'description words.</p>', unsafe_allow_html=True)
