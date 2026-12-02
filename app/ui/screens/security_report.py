"""Security report: weak, reused and old passwords, computed in the UI."""

from __future__ import annotations

from datetime import datetime, timezone

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core.generator import strength_for
from app.core.vault import VaultService
from app.ui.components.buttons import AppButton
from app.ui.components.cards import Card
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.ring_chart import RingChart


def _age_days(value: str | None) -> int | None:
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - moment).days


def _stat_card(
    title: str, count: int, description: str, on_review=None
) -> QWidget:
    card = Card(margins=(18, 16, 18, 16), spacing=4)
    header = QHBoxLayout()
    header.setSpacing(8)
    value = QLabel(str(count))
    value.setObjectName("Title")
    header.addWidget(value)
    header.addStretch(1)
    review = AppButton("Review", "link")
    if on_review is not None:
        review.clicked.connect(on_review)
    header.addWidget(review)
    card.body.addLayout(header)
    name = QLabel(title)
    name.setStyleSheet("font-weight: 600;")
    card.body.addWidget(name)
    note = QLabel(description)
    note.setObjectName("Caption")
    note.setWordWrap(True)
    card.body.addWidget(note)
    return card


class SecurityReportDialog(FramelessDialog):
    """Reads the unlocked entries and scores their password hygiene."""

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent, "Security report", width=620)
        entries = vault.entries()
        passwords = [entry for entry in entries if entry.password]
        weak = [entry for entry in passwords if strength_for(entry.password)[0] <= 1]
        seen: dict[str, int] = {}
        for entry in passwords:
            seen[entry.password] = seen.get(entry.password, 0) + 1
        reused = [entry for entry in passwords if seen[entry.password] > 1]
        old = [
            entry
            for entry in passwords
            if (_age_days(entry.updated_at) or 0) > 180
        ]
        healthy = [
            entry
            for entry in passwords
            if strength_for(entry.password)[0] >= 3
            and seen[entry.password] == 1
            and (_age_days(entry.updated_at) or 0) <= 180
        ]
        score = len(healthy) / len(passwords) if passwords else 0.0

        hero = QHBoxLayout()
        hero.setSpacing(22)
        ring = RingChart(score, "Vault score")
        hero.addWidget(ring)

        summary = QVBoxLayout()
        summary.setSpacing(6)
        title = QLabel("Your password health")
        title.setObjectName("Heading")
        summary.addWidget(title)
        if entries:
            text = (
                f"{len(healthy)} of {len(passwords)} saved passwords are strong, unique "
                "and up to date. Fix the items below to raise the score."
            )
        else:
            text = "Add a few logins and CipherBox will score their password health here."
        caption = QLabel(text)
        caption.setObjectName("Muted")
        caption.setWordWrap(True)
        summary.addWidget(caption)
        summary.addStretch(1)
        hero.addLayout(summary, 1)
        self.content.addLayout(hero)

        self._review = QLabel("")
        self._review.setObjectName("InfoBanner")
        self._review.setWordWrap(True)
        self._review.hide()

        def review(entries_list, empty_text: str) -> None:
            if not entries_list:
                self._review.setText(empty_text)
            else:
                names = ", ".join(entry.site for entry in entries_list[:8])
                more = "" if len(entries_list) <= 8 else f" and {len(entries_list) - 8} more"
                self._review.setText(f"Review these entries: {names}{more}.")
            self._review.show()

        stats = QHBoxLayout()
        stats.setSpacing(12)
        stats.addWidget(
            _stat_card(
                "Weak passwords",
                len(weak),
                "Fewer than 2 strength segments.",
                lambda: review(weak, "No weak passwords. Every saved secret has decent strength."),
            )
        )
        stats.addWidget(
            _stat_card(
                "Reused passwords",
                len(reused),
                "The same secret on several sites.",
                lambda: review(reused, "No reused passwords. Every login has a unique secret."),
            )
        )
        stats.addWidget(
            _stat_card(
                "Old passwords",
                len(old),
                "Not changed in the last 180 days.",
                lambda: review(old, "No old passwords. Everything was updated recently."),
            )
        )
        self.content.addLayout(stats)
        self.add_widget(self._review)

        foot = QLabel(
            "The score is calculated on this PC from the decrypted entries. "
            "Nothing is uploaded."
        )
        foot.setObjectName("Faint")
        foot.setWordWrap(True)
        self.add_widget(foot)

        close = AppButton("Close", "secondary")
        close.clicked.connect(self.accept)
        self.content.addWidget(close, alignment=Qt.AlignRight)

