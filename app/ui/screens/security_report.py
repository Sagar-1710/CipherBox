"""Security report: one summary sentence and three plain rows."""

from __future__ import annotations

from datetime import datetime, timezone

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core.generator import strength_for
from app.core.vault import VaultService
from app.ui.components.buttons import AppButton
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.typography import SerifLabel
from app.ui.theme import ui_font
from app.ui.theme.colors import palette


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


class _ReportRow(QFrame):
    """Name, count and a Review text button, separated by a hairline."""

    def __init__(self, title: str, count: int, on_review, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("FieldRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 11)
        layout.setSpacing(12)

        name = QLabel(title)
        name.setFont(ui_font(13))
        layout.addWidget(name, 1)

        value = QLabel(str(count))
        value.setFont(ui_font(15))
        layout.addWidget(value)

        review = AppButton("Review", "link")
        review.clicked.connect(on_review)
        layout.addWidget(review)


class SecurityReportDialog(FramelessDialog):
    """Reads the unlocked entries and scores their password hygiene."""

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent, "Security report", width=540, close_on_outside_click=True)
        entries = vault.entries()
        passwords = [entry for entry in entries if entry.password]
        weak = [entry for entry in passwords if strength_for(entry.password)[0] <= 1]
        seen: dict[str, int] = {}
        for entry in passwords:
            seen[entry.password] = seen.get(entry.password, 0) + 1
        reused = [entry for entry in passwords if seen[entry.password] > 1]
        old = [entry for entry in passwords if (_age_days(entry.updated_at) or 0) > 180]
        healthy = [
            entry
            for entry in passwords
            if strength_for(entry.password)[0] >= 3
            and seen[entry.password] == 1
            and (_age_days(entry.updated_at) or 0) <= 180
        ]

        total = len(passwords)
        attention = len({id(entry) for entry in weak + reused + old})
        if not total:
            summary = "Nothing to check yet."
        elif attention:
            noun = "password needs" if attention == 1 else "passwords need"
            summary = f"{attention} {noun} attention."
        else:
            summary = "Every password looks current."

        layout = QVBoxLayout()
        layout.setSpacing(4)
        layout.addWidget(SerifLabel(summary, 22))

        detail = QLabel(
            f"{len(healthy)} of {total} saved passwords are strong, unique and current."
            if total
            else "Add a login and CipherBox will check it here."
        )
        detail.setObjectName("Secondary")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        self.content.addLayout(layout)

        self._review = QLabel("")
        self._review.setObjectName("Secondary")
        self._review.setWordWrap(True)
        self._review.hide()

        def review(entries_list, empty_text: str) -> None:
            if not entries_list:
                self._review.setText(empty_text)
            else:
                names = ", ".join(entry.site for entry in entries_list[:6])
                more = "" if len(entries_list) <= 6 else f" and {len(entries_list) - 6} more"
                self._review.setText(f"{names}{more}")
            self._review.show()

        rows = QWidget()
        rows_layout = QVBoxLayout(rows)
        rows_layout.setContentsMargins(0, 0, 0, 0)
        rows_layout.setSpacing(0)
        rows_layout.addWidget(
            _ReportRow(
                "Weak",
                len(weak),
                lambda: review(weak, "No weak passwords."),
            )
        )
        rows_layout.addWidget(
            _ReportRow(
                "Reused",
                len(reused),
                lambda: review(reused, "No reused passwords."),
            )
        )
        rows_layout.addWidget(
            _ReportRow(
                "Old",
                len(old),
                lambda: review(old, "Nothing older than 180 days."),
            )
        )
        self.add_widget(rows)
        self.add_widget(self._review)

        foot = QLabel("Calculated on this PC while the vault is unlocked.")
        foot.setObjectName("Faint")
        foot.setWordWrap(True)
        self.add_widget(foot)
