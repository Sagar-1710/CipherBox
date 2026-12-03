"""Main vault screen: sidebar, entry list and the "Emerald Noir" detail view."""

from __future__ import annotations

import getpass
from datetime import datetime
from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QTimer,
    QUrl,
    Qt,
    Signal,
)
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QBoxLayout,
    QButtonGroup,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import strength_for
from app.core.vault import VaultService
from app.db.models import Entry
from app.services.clipboard import ClipboardService
from app.ui.components import icons
from app.ui.components.aurora import apply_shadow
from app.ui.components.avatar import AvatarTile, color_for
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.cards import Card, Chip
from app.ui.components.chips import CountPill, FilterChip, FilterPillLabel
from app.ui.components.dialogs import confirm
from app.ui.components.drawer import Drawer
from app.ui.components.elided import ElidedLabel
from app.ui.components.empty_state import EmptyState
from app.ui.components.entry_row import EntryCard
from app.ui.components.inputs import SearchField, StrengthMeter
from app.ui.components.sidebar_item import SidebarItem
from app.ui.components.totp_ring import TotpRing
from app.ui.components.wordmark import Wordmark
from app.ui.theme.colors import palette
from app.ui.theme.tokens import MOTION, WINDOW

FILTERS = (
    ("All", "all"),
    ("Logins", "login"),
    ("Cards", "card"),
    ("Notes", "note"),
    ("Wi-Fi", "wifi"),
)


def _format_timestamp(value: str | None) -> str:
    if not value:
        return "unknown"
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y, %H:%M")
    except ValueError:
        return value


def _entry_matches_filter(entry: Entry, kind: str) -> bool:
    if kind == "all":
        return True
    category = entry.category.casefold()
    site = entry.site.casefold()
    text = " ".join((site, category, entry.notes.casefold()))
    if kind == "login":
        return bool(entry.password)
    if kind == "note":
        return not entry.password
    if kind == "card":
        return any(word in category or word in site for word in ("card", "bank", "finance"))
    if kind == "wifi":
        return "wifi" in text or "wi-fi" in text or "wireless" in text
    return True


class VaultScreen(QWidget):
    """The unlocked workspace."""

    lock_requested = Signal()
    settings_requested = Signal()
    import_requested = Signal()

    def __init__(
        self,
        vault: VaultService,
        clipboard: ClipboardService,
        notify: Callable[..., None],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PageBody")
        self._vault = vault
        self._clipboard = clipboard
        self._notify = notify

        self._selected_id: int | None = None
        self._category: str | None = None
        self._mode = "all"
        self._filter = "all"
        self._password_visible = False
        self._collapsed = False
        self._auto_collapsed = False
        self._first_load = True
        self._nav_items: list[SidebarItem] = []
        self._category_items: dict[str, SidebarItem] = {}
        self._drawer: Drawer | None = None
        self._row_animations: list[QPropertyAnimation] = []
        self._copy_timers: dict[int, QTimer] = {}

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_list_panel())
        root.addWidget(self._build_detail_panel(), 1)

        self._sidebar_animation: QParallelAnimationGroup | None = None

    # ------------------------------------------------------------- sidebar
    def _build_sidebar(self) -> QWidget:
        self._sidebar = QFrame()
        self._sidebar.setObjectName("Sidebar")
        self._sidebar.setMinimumWidth(WINDOW["sidebar_rail"])
        self._sidebar.setMaximumWidth(WINDOW["sidebar"])

        layout = QVBoxLayout(self._sidebar)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(6)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        self._brand_row = brand
        self._logo = QLabel()
        self._logo.setPixmap(icons.logo_pixmap(28))
        brand.addWidget(self._logo, alignment=Qt.AlignHCenter)
        self._wordmark = Wordmark(18)
        brand.addWidget(self._wordmark)
        brand.addStretch(1)
        self._collapse_button = IconButton(
            "chevron-left", 16, palette().text_muted, "Collapse sidebar"
        )
        self._collapse_button.setFixedSize(28, 28)
        self._collapse_button.clicked.connect(self._toggle_sidebar)
        brand.addWidget(self._collapse_button, alignment=Qt.AlignHCenter)
        layout.addLayout(brand)
        layout.addSpacing(18)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        self._all_item = self._nav_item("All items", "all-items")
        self._all_item.clicked.connect(lambda: self._set_mode("all"))
        self._favorites_item = self._nav_item("Favorites", "star")
        self._favorites_item.clicked.connect(lambda: self._set_mode("favorites"))
        self._recent_item = self._nav_item("Recently used", "clock")
        self._recent_item.clicked.connect(lambda: self._set_mode("recent"))
        self._report_item = self._nav_item("Security report", "shield-check")
        self._report_item.clicked.connect(self._open_security_report)
        for item in (
            self._all_item,
            self._favorites_item,
            self._recent_item,
            self._report_item,
        ):
            layout.addWidget(item)

        layout.addSpacing(16)
        caption_row = QHBoxLayout()
        caption_row.setContentsMargins(10, 0, 6, 2)
        self._categories_caption = QLabel("CATEGORIES")
        self._categories_caption.setObjectName("SectionLabel")
        caption_row.addWidget(self._categories_caption)
        caption_row.addStretch(1)
        self._add_category_button = IconButton("plus", 13, palette().text_muted, "New category")
        self._add_category_button.setFixedSize(22, 22)
        self._add_category_button.clicked.connect(self._add_category)
        caption_row.addWidget(self._add_category_button)
        layout.addLayout(caption_row)

        self._category_container = QWidget()
        self._category_layout = QVBoxLayout(self._category_container)
        self._category_layout.setContentsMargins(0, 0, 0, 0)
        self._category_layout.setSpacing(2)
        layout.addWidget(self._category_container)
        layout.addStretch(1)

        self._user_card = QFrame()
        self._user_card.setObjectName("Card")
        user_layout = QHBoxLayout(self._user_card)
        user_layout.setContentsMargins(10, 8, 10, 8)
        user_layout.setSpacing(10)
        user = getpass.getuser() or "Local user"
        self._user_avatar = AvatarTile(user, 34)
        user_layout.addWidget(self._user_avatar)
        user_text = QVBoxLayout()
        user_text.setSpacing(1)
        self._user_name = QLabel(user[:18])
        self._user_name.setStyleSheet("font-weight: 600; font-size: 12px;")
        user_text.addWidget(self._user_name)
        status_row = QHBoxLayout()
        status_row.setSpacing(5)
        dot = QLabel()
        dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background: {palette().success}; border-radius: 3px;")
        status_row.addWidget(dot)
        self._user_status = QLabel("Vault unlocked")
        self._user_status.setObjectName("Caption")
        self._user_status.setStyleSheet("font-size: 11px;")
        status_row.addWidget(self._user_status)
        status_row.addStretch(1)
        user_text.addLayout(status_row)
        user_layout.addLayout(user_text, 1)
        layout.addWidget(self._user_card)
        layout.addSpacing(8)

        self._settings_item = self._nav_item("Settings", "settings")
        self._settings_item.clicked.connect(self._open_settings_tab)
        layout.addWidget(self._settings_item)

        self._lock_button = AppButton("Lock vault", "outline", "lock", 16)
        self._lock_button.setMinimumHeight(40)
        self._lock_button.clicked.connect(self.lock_requested.emit)
        layout.addWidget(self._lock_button)

        self._sync_nav_state()
        return self._sidebar

    def _nav_item(
        self, text: str, icon_name: str, checkable: bool = True
    ) -> SidebarItem:
        item = SidebarItem(text, icon_name, checkable=checkable, compact=self._collapsed)
        if checkable:
            self._nav_group.addButton(item)
        self._nav_items.append(item)
        return item

    def _toggle_sidebar(self) -> None:
        self._auto_collapsed = False
        self._set_sidebar_collapsed(not self._collapsed, animate=True)

    def _set_sidebar_collapsed(self, collapsed: bool, animate: bool = True) -> None:
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        target = WINDOW["sidebar_rail"] if collapsed else WINDOW["sidebar"]

        if animate:
            start_min = self._sidebar.minimumWidth()
            start_max = self._sidebar.maximumWidth()
            group = QParallelAnimationGroup(self)
            for prop in (b"minimumWidth", b"maximumWidth"):
                animation = QPropertyAnimation(self._sidebar, prop, self)
                animation.setDuration(MOTION["slow"])
                animation.setStartValue(
                    start_min if prop == b"minimumWidth" else start_max
                )
                animation.setEndValue(target)
                animation.setEasingCurve(QEasingCurve.OutCubic)
                group.addAnimation(animation)
            if collapsed:
                self._apply_compact(True)
            else:
                group.finished.connect(lambda: self._apply_compact(False))
            group.start()
            self._sidebar_animation = group
        else:
            self._sidebar.setMinimumWidth(target)
            self._sidebar.setMaximumWidth(target)
            self._apply_compact(collapsed)

        self._collapse_button.set_icon_name(
            "chevron-right" if collapsed else "chevron-left"
        )
        self._collapse_button.setToolTip(
            "Expand sidebar" if collapsed else "Collapse sidebar"
        )

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        if not hasattr(self, "_sidebar"):
            return
        # Below 1080 px the 260 px sidebar leaves the detail panel too narrow,
        # so it becomes an icon rail automatically; widening restores it.
        if self.width() < 1080 and not self._collapsed:
            self._auto_collapsed = True
            self._set_sidebar_collapsed(True, animate=False)
        elif self.width() >= 1080 and self._collapsed and self._auto_collapsed:
            self._auto_collapsed = False
            self._set_sidebar_collapsed(False, animate=False)

    def _apply_compact(self, compact: bool) -> None:
        # The rail is 72 px wide with 14 px margins, so a horizontal brand row
        # cannot fit the 28 px logo next to the 28 px collapse button: it is
        # stacked below the logo instead of squeezing the logo out of shape.
        self._brand_row.setDirection(
            QBoxLayout.TopToBottom if compact else QBoxLayout.LeftToRight
        )
        self._brand_row.setSpacing(6 if compact else 10)
        self._wordmark.setVisible(not compact)
        self._categories_caption.setVisible(not compact)
        self._add_category_button.setVisible(not compact)
        self._user_name.setVisible(not compact)
        self._user_status.setVisible(not compact)
        self._user_card.layout().setContentsMargins(
            5 if compact else 10, 8, 5 if compact else 10, 8
        )
        for item in self._nav_items:
            item.set_compact(compact)
        for item in self._category_items.values():
            item.set_compact(compact)
        self._lock_button.setText("" if compact else "Lock vault")
        self._lock_button.setToolTip("Lock vault" if compact else "")

    def sync_nav_state(self) -> None:
        """Restore the active highlight after a dialog-driven tab closes."""
        self._sync_nav_state()

    def _sync_nav_state(self) -> None:
        self._all_item.setChecked(self._mode == "all" and self._category is None)
        self._favorites_item.setChecked(
            self._mode == "favorites" and self._category is None
        )
        self._recent_item.setChecked(self._mode == "recent" and self._category is None)
        for category, item in self._category_items.items():
            item.setChecked(self._category == category)

    # ---------------------------------------------------------- list panel
    def _build_list_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("ListPanel")
        panel.setFixedWidth(WINDOW["list"])

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 22, 18, 14)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(10)
        self._list_title = QLabel("All items")
        self._list_title.setObjectName("Title")
        header.addWidget(self._list_title)
        self._count_label = CountPill("0")
        header.addWidget(self._count_label, alignment=Qt.AlignVCenter)
        header.addStretch(1)
        new_button = AppButton("New", "primary", "plus", 16)
        new_button.setFixedHeight(44)
        new_button.setMinimumWidth(96)
        new_button.clicked.connect(lambda: self.new_entry())
        header.addWidget(new_button)
        layout.addLayout(header)

        self.search = SearchField("Search vault")
        self.search.textChanged.connect(self._on_search)
        layout.addWidget(self.search)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(6)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        self._chips: dict[str, FilterChip] = {}
        for label, key in FILTERS:
            chip = FilterChip(label)
            chip.setChecked(key == "all")
            chip.clicked.connect(lambda _=False, name=key: self._set_filter(name))
            self._chip_group.addButton(chip)
            chip_row.addWidget(chip)
            self._chips[key] = chip
        chip_row.addStretch(1)
        layout.addLayout(chip_row)

        self._list_stack = QStackedWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 2, 6, 2)
        self._rows_layout.setSpacing(12)
        self._rows_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self._rows_container)
        self._list_stack.addWidget(scroll)

        self._list_empty = EmptyState(
            "empty-vault",
            "Your vault is ready",
            "Add your first login to get started.",
            "Add login",
            "plus",
            "Import from a file",
            illustration_size=200,
        )
        self._list_empty.action_clicked.connect(self._empty_action)
        self._list_empty.secondary_clicked.connect(self.import_requested.emit)
        self._list_stack.addWidget(self._list_empty)
        layout.addWidget(self._list_stack, 1)

        footer = QLabel("Ctrl+N new   ·   Ctrl+F search   ·   Ctrl+L lock")
        footer.setObjectName("Faint")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        return panel

    # -------------------------------------------------------- detail panel
    def _build_detail_panel(self) -> QWidget:
        container = QWidget()
        outer = QVBoxLayout(container)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._detail_stack = QStackedWidget()
        self._detail_stack.addWidget(self._build_detail_empty())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignTop)

        # Hero header
        header = QHBoxLayout()
        header.setSpacing(16)
        self._avatar = AvatarTile("?", 64)
        header.addWidget(self._avatar)

        identity = QVBoxLayout()
        identity.setSpacing(7)
        self._name = ElidedLabel("")
        self._name.setObjectName("Title")
        self._name.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        identity.addWidget(self._name)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(8)
        self._url_button = FilterPillLabel("")
        # Ignored width lets a long address shrink and elide instead of
        # pushing the whole detail column past the window edge.
        self._url_button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self._url_button.clicked.connect(self._open_url)
        self._url_button.hide()
        chip_row.addWidget(self._url_button, 3)
        self._category_chip = Chip("")
        # Fixed keeps the chip hugging its label instead of growing into a bar.
        self._category_chip.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        chip_row.addWidget(self._category_chip)
        # The row must be able to grow so the title above it is not capped at
        # the width of the two chips.
        chip_row.addStretch(1)
        identity.addLayout(chip_row)
        header.addLayout(identity, 1)

        self._favorite_button = IconButton("star", 18, palette().text_muted, "Favorite")
        self._favorite_button.clicked.connect(self._toggle_favorite)
        header.addWidget(self._favorite_button, alignment=Qt.AlignTop)

        edit_button = IconButton("edit", 18, palette().text_muted, "Edit entry")
        edit_button.clicked.connect(self.edit_entry)
        header.addWidget(edit_button, alignment=Qt.AlignTop)

        delete_button = IconButton("trash", 18, palette().danger, "Delete entry")
        delete_button.clicked.connect(self.delete_entry)
        header.addWidget(delete_button, alignment=Qt.AlignTop)
        layout.addLayout(header)

        # Username
        self._username_value = self._value_label()
        self._copy_username_button = self._action_button("copy", "Copy username", self._copy_username)
        layout.addWidget(
            self._field_card("USERNAME", self._username_value, [self._copy_username_button])
        )

        # Password
        self._password_value = self._value_label(mono=True, size=18)
        self._eye_button = self._action_button("eye", "Show password", self._toggle_password)
        self._copy_password_button = self._action_button(
            "copy", "Copy password", self._copy_password
        )
        self._meter = StrengthMeter()
        self._meter.setFixedHeight(34)
        password_row = QHBoxLayout()
        password_row.setSpacing(8)
        password_row.addWidget(self._password_value, 1)
        password_row.addWidget(self._eye_button)
        password_row.addWidget(self._copy_password_button)
        password_widget = QWidget()
        password_widget.setLayout(password_row)
        password_row.setContentsMargins(0, 0, 0, 0)
        password_card = self._field_card("PASSWORD", password_widget, [])
        password_card.body.addWidget(self._meter)
        layout.addWidget(password_card)

        # Website
        self._website_value = self._value_label()
        self._open_button = self._action_button("globe", "Open website", self._open_url)
        layout.addWidget(
            self._field_card("WEBSITE", self._website_value, [self._open_button])
        )

        # Notes
        self._notes_value = self._value_label(muted=True, wrap=True)
        layout.addWidget(self._field_card("NOTES", self._notes_value, []))

        # TOTP
        self._totp_card = Card(margins=(18, 12, 14, 14), spacing=4)
        totp_caption = QLabel("ONE-TIME PASSWORD")
        totp_caption.setObjectName("FieldLabel")
        self._totp_card.body.addWidget(totp_caption)
        totp_row = QHBoxLayout()
        totp_row.setSpacing(12)
        self._totp_code = QLabel("------")
        mono = QFont(["Cascadia Mono", "Consolas", "Courier New"])
        mono.setPixelSize(24)
        mono.setWeight(QFont.DemiBold)
        self._totp_code.setFont(mono)
        totp_row.addWidget(self._totp_code)
        totp_row.addStretch(1)
        self._totp_ring = TotpRing(44)
        totp_row.addWidget(self._totp_ring)
        self._totp_ring.code_changed.connect(self._on_totp_code)
        self._copy_totp_button = self._action_button(
            "copy", "Copy one-time code", self._copy_totp
        )
        totp_row.addWidget(self._copy_totp_button)
        self._totp_card.body.addLayout(totp_row)
        self._totp_card.hide()
        layout.addWidget(self._totp_card)

        self._meta_label = QLabel("")
        self._meta_label.setObjectName("Faint")
        layout.addSpacing(4)
        layout.addWidget(self._meta_label)
        layout.addStretch(1)

        scroll.setWidget(content)
        self._detail_stack.addWidget(scroll)
        outer.addWidget(self._detail_stack)
        return container

    def _build_detail_empty(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(6)
        layout.addStretch(1)

        illustration = QLabel()
        illustration.setAlignment(Qt.AlignCenter)
        illustration.setPixmap(icons.illustration_pixmap("no-selection", 210))
        layout.addWidget(illustration)

        title = QLabel("Select an entry to view details")
        title.setObjectName("Heading")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Decrypted fields appear here while the vault is unlocked.")
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        subtitle.setMinimumHeight(50)
        subtitle.setMaximumWidth(380)
        layout.addWidget(subtitle, alignment=Qt.AlignHCenter)
        layout.addSpacing(18)

        shortcuts = QHBoxLayout()
        shortcuts.setSpacing(10)
        shortcuts.addStretch(1)
        for key, label in (("Ctrl+N", "New entry"), ("Ctrl+F", "Search"), ("Ctrl+L", "Lock")):
            shortcuts.addWidget(self._shortcut_chip(key, label))
        shortcuts.addStretch(1)
        layout.addLayout(shortcuts)
        layout.addStretch(1)
        return page

    @staticmethod
    def _shortcut_chip(key: str, label: str) -> QWidget:
        widget = QWidget()
        row = QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        cap = QLabel(key)
        cap.setObjectName("KeyCap")
        row.addWidget(cap)
        text = QLabel(label)
        text.setObjectName("Caption")
        row.addWidget(text)
        return widget

    def _value_label(
        self, mono: bool = False, size: int = 14, muted: bool = False, wrap: bool = False
    ) -> QLabel:
        # Values elide with an ellipsis instead of being chopped mid-glyph at
        # the card edge; notes wrap because they are multi-line.
        label: QLabel = QLabel("") if wrap else ElidedLabel("")
        label.setObjectName("Muted" if muted else "Body")
        label.setTextFormat(Qt.PlainText)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        if wrap:
            label.setWordWrap(True)
        if mono:
            font = QFont(["Cascadia Mono", "Consolas", "Courier New"])
            font.setPixelSize(size)
            label.setFont(font)
        return label

    def _action_button(self, name: str, tooltip: str, callback) -> IconButton:
        button = IconButton(name, 17, palette().text_muted, tooltip)
        button.setFixedSize(32, 32)
        button.clicked.connect(callback)
        return button

    def _field_card(
        self, caption: str, value: QWidget, buttons: list[IconButton]
    ) -> Card:
        card = Card(margins=(18, 12, 14, 14), spacing=4)
        caption_label = QLabel(caption)
        caption_label.setObjectName("FieldLabel")
        card.body.addWidget(caption_label)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(value, 1)
        for button in buttons:
            row.addWidget(button, alignment=Qt.AlignTop)
        card.body.addLayout(row)
        return card

    # --------------------------------------------------------------- data
    def reload(self) -> None:
        if not self._vault.is_unlocked:
            return
        self._refresh_categories()
        self._refresh_counts()
        self._refresh_list()

    def reset_state(self) -> None:
        self._selected_id = None
        self._category = None
        self._mode = "all"
        self._filter = "all"
        self._password_visible = False
        self._first_load = True
        self._chips["all"].setChecked(True)
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._clear_rows()
        self._clear_categories()
        self._totp_ring.stop()
        self._totp_card.hide()
        if self._drawer is not None:
            self._drawer.hide()
        self._list_title.setText("All items")
        self._count_label.setText("0")
        self._detail_stack.setCurrentIndex(0)
        self._sync_nav_state()

    def refresh_theme(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(28))
        self._wordmark.update()
        if self._vault.is_unlocked:
            self.reload()
        else:
            self.update()

    def refresh_icon(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(28))

    def _refresh_counts(self) -> None:
        entries = self._vault.entries()
        favorites = sum(1 for entry in entries if entry.favorite)
        self._all_item.set_badge(len(entries))
        self._favorites_item.set_badge(favorites)
        self._recent_item.set_badge(None)

    def _refresh_categories(self) -> None:
        if not self._vault.is_unlocked:
            return
        counts: dict[str, int] = {}
        for entry in self._vault.entries():
            counts[entry.category] = counts.get(entry.category, 0) + 1
        self._clear_categories()
        for category in sorted(counts, key=str.casefold):
            dot = color_for(category)
            item = SidebarItem(
                category,
                dot_color=dot,
                compact=self._collapsed,
            )
            item.set_badge(counts[category])
            item.clicked.connect(lambda _=False, name=category: self._set_category(name))
            self._nav_group.addButton(item)
            self._category_layout.addWidget(item)
            self._category_items[category] = item
        self._sync_nav_state()

    def _clear_categories(self) -> None:
        for category, item in list(self._category_items.items()):
            self._category_layout.removeWidget(item)
            self._nav_group.removeButton(item)
            item.hide()
            item.setParent(None)
            item.deleteLater()
            del self._category_items[category]

    def _clear_rows(self) -> None:
        self._row_animations.clear()
        while self._rows_layout.count():
            item = self._rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

    def _current_entries(self) -> list[Entry]:
        query = self.search.text()
        if self._mode == "recent":
            entries = self._vault.search(query, self._category, favorites_only=False)
            entries.sort(key=lambda entry: entry.updated_at or "", reverse=True)
        else:
            entries = self._vault.search(
                query,
                self._category,
                favorites_only=self._mode == "favorites",
            )
        return [entry for entry in entries if _entry_matches_filter(entry, self._filter)]

    def _refresh_list(self) -> None:
        if not self._vault.is_unlocked:
            return
        entries = self._current_entries()
        ids = {entry.id for entry in entries}
        if self._selected_id not in ids:
            self._selected_id = entries[0].id if entries else None
            self._password_visible = False

        self._clear_rows()
        current_header = None
        card_index = 0
        for entry in entries:
            header = "Favorites" if entry.favorite else (entry.site or "#")[0].upper()
            if header != current_header:
                current_header = header
                label = QLabel(header, self._rows_container)
                label.setObjectName("SectionLabel")
                label.setContentsMargins(6, 8, 0, 0)
                self._rows_layout.addWidget(label)
            card = EntryCard(
                entry,
                selected=entry.id == self._selected_id,
                parent=self._rows_container,
            )
            card.clicked.connect(self._select_entry)
            card.copy_username.connect(self._copy_entry_username)
            card.copy_password.connect(self._copy_entry_password)
            card.star_toggled.connect(self._star_entry)
            self._rows_layout.addWidget(card)
            if self._first_load:
                self._fade_in(card, card_index)
            card_index += 1
        self._rows_layout.addStretch(1)
        self._first_load = False

        count = len(entries)
        self._count_label.setText(str(count))
        if self._mode == "favorites":
            title = "Favorites"
        elif self._mode == "recent":
            title = "Recently used"
        elif self._category:
            title = self._category
        else:
            title = "All items"
        self._list_title.setToolTip(title)
        # The heading shares its row with the count pill and the New button, so
        # long category names are elided to the space that is actually left.
        header_width = self._list_title.parentWidget().width()
        title_budget = max(80, header_width - 24 - 18 - 34 - 96 - 30)
        self._list_title.setText(
            self._list_title.fontMetrics().elidedText(title, Qt.ElideRight, title_budget)
        )

        if entries:
            self._list_stack.setCurrentIndex(0)
        else:
            total = self._vault.count()
            if total == 0:
                self._list_empty.set_content(
                    "empty-vault",
                    "Your vault is ready",
                    "Add your first login to get started.",
                    "Add login",
                )
                self._list_empty.secondary.setVisible(True)
            elif self.search.text():
                self._list_empty.set_content(
                    "no-results",
                    "Nothing matches your search",
                    "Try a different word, or clear the search to see everything.",
                    "Clear search",
                )
                self._list_empty.secondary.setVisible(False)
            else:
                self._list_empty.set_content(
                    "no-results",
                    "Nothing in this filter",
                    "Change the filter or category to see more entries.",
                    "Show all entries",
                )
                self._list_empty.secondary.setVisible(False)
            self._list_stack.setCurrentIndex(1)

        self._render_detail()

    def _empty_action(self) -> None:
        """The empty-state button adapts to why the list is empty."""
        if self._vault.count() == 0:
            self.new_entry()
            return
        if self.search.text():
            self.search.clear()
            return
        self._filter = "all"
        self._chips["all"].setChecked(True)
        self._mode = "all"
        self._category = None
        self._sync_nav_state()
        self._refresh_list()

    def _fade_in(self, widget: QWidget, index: int) -> None:
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(0.0)
        widget.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", widget)
        animation.setDuration(200)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.OutCubic)

        def start() -> None:
            animation.start()

        def finish() -> None:
            try:
                widget.setGraphicsEffect(None)
            except RuntimeError:
                pass

        animation.finished.connect(finish)
        QTimer.singleShot(index * 30, start)
        self._row_animations.append(animation)

    def _render_detail(self) -> None:
        entry = None
        if self._selected_id is not None and self._vault.is_unlocked:
            entry = self._vault.get_entry(self._selected_id)
        if entry is None:
            self._detail_stack.setCurrentIndex(0)
            self._totp_ring.stop()
            return

        self._detail_stack.setCurrentIndex(1)
        self._avatar.set_text(entry.initial)
        self._name.setText(entry.site)
        self._username_value.setText(entry.username or "No username saved")
        category = entry.category
        self._category_chip.setText(
            category if len(category) <= 18 else category[:17].rstrip() + "\u2026"
        )
        self._category_chip.setToolTip(category)
        self._notes_value.setText(entry.notes or "No notes added.")
        self._meta_label.setText(
            f"Created {_format_timestamp(entry.created_at)}"
            f"   ·   Last modified {_format_timestamp(entry.updated_at)}"
        )

        if entry.url:
            display = entry.url.replace("https://", "").replace("http://", "").rstrip("/")
            self._url_button.set_full_text(display)
            # Hug the text, but never ask for more room than the row has.
            text_width = self._url_button.fontMetrics().horizontalAdvance(display)
            self._url_button.setMaximumWidth(max(60, min(320, text_width + 28)))
            self._url_button.setToolTip(entry.url)
            self._url_button.show()
        else:
            self._url_button.hide()
        self._website_value.setText(entry.url or "No website saved")

        self._favorite_button.set_color(
            palette().warning if entry.favorite else palette().text_muted
        )
        self._favorite_button.set_icon_name("star-filled" if entry.favorite else "star")
        self._favorite_button.setToolTip(
            "Remove from favorites" if entry.favorite else "Add to favorites"
        )

        self._password_value.setText(
            entry.password if self._password_visible else "\u2022" * 12
        )
        # Never expose the secret through an elided-label tooltip.
        self._password_value.setToolTip("")
        self._eye_button.set_icon_name("eye-off" if self._password_visible else "eye")
        self._eye_button.setToolTip(
            "Hide password" if self._password_visible else "Show password"
        )
        self._copy_username_button.setEnabled(bool(entry.username))
        self._copy_password_button.setEnabled(bool(entry.password))
        self._eye_button.setEnabled(bool(entry.password))
        self._meter.setVisible(bool(entry.password))
        self._meter.set_password(entry.password)

        if entry.totp_secret:
            self._totp_card.show()
            self._totp_ring.set_secret(entry.totp_secret)
        else:
            self._totp_card.hide()
            self._totp_ring.stop()

    def _on_totp_code(self, code: str) -> None:
        self._totp_code.setText(code or "------")

    # ------------------------------------------------------------ filters
    def _on_search(self, _text: str) -> None:
        self._refresh_list()

    def _set_filter(self, kind: str) -> None:
        self._filter = kind
        self._chips[kind].setChecked(True)
        self._refresh_list()

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        self._category = None
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._sync_nav_state()
        self._refresh_list()

    def _set_category(self, category: str) -> None:
        self._mode = "all"
        self._category = category
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._sync_nav_state()
        self._refresh_list()

    def focus_search(self) -> None:
        self.search.setFocus()
        self.search.selectAll()

    def _select_entry(self, entry_id: int) -> None:
        self._selected_id = entry_id
        self._password_visible = False
        self._refresh_list()

    # ------------------------------------------------------------ actions
    def _open_form(self, entry: Entry | None = None, default_category: str = "") -> None:
        from app.ui.screens.entry_dialog import EntryForm

        if self._drawer is not None:
            self._drawer.hide()
            self._drawer.deleteLater()
        drawer = Drawer(self)
        form = EntryForm(
            self._vault,
            self._clipboard,
            entry=entry,
            default_category=default_category,
        )
        drawer.body.addWidget(form)
        form.cancelled.connect(drawer.close_drawer)
        form.saved.connect(lambda entry_id: self._on_saved(entry_id, entry is None, drawer))
        self._drawer = drawer
        drawer.open()

    def _on_saved(self, entry_id: int, created: bool, drawer: Drawer) -> None:
        drawer.close_drawer()
        if entry_id:
            self._selected_id = entry_id
        self.reload()
        self._notify(
            "Entry saved to the vault." if created else "Entry updated.",
            "success",
        )

    def new_entry(self, default_category: str = "") -> None:
        if not self._vault.is_unlocked:
            return
        self._open_form(default_category=default_category)

    def edit_entry(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry is None:
            return
        self._open_form(entry=entry)

    def delete_entry(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry is None:
            return
        if not confirm(
            self.window(),
            "Delete this entry?",
            f'"{entry.site}" and its encrypted data will be permanently removed. '
            "This cannot be undone.",
            confirm_text="Delete entry",
        ):
            return
        self._vault.delete_entry(entry.id)
        self._selected_id = None
        self.reload()
        self._notify("Entry deleted.", "warning")

    def _add_category(self) -> None:
        from app.ui.components.dialogs import prompt_text

        name = prompt_text(
            self.window(),
            "New category",
            "Name the category. Add an entry to keep it in your vault.",
            placeholder="Streaming",
        )
        if name:
            self.new_entry(default_category=name.strip())

    def _open_security_report(self) -> None:
        from app.ui.screens.security_report import SecurityReportDialog

        self._report_item.setChecked(True)
        dialog = SecurityReportDialog(self._vault, self.window())
        dialog.exec()
        self._sync_nav_state()

    def _open_settings_tab(self) -> None:
        self._settings_item.setChecked(True)
        self.settings_requested.emit()

    def _toggle_favorite(self) -> None:
        if self._selected_id is None:
            return
        self._vault.toggle_favorite(self._selected_id)
        self.reload()

    def _star_entry(self, entry_id: int) -> None:
        self._vault.toggle_favorite(entry_id)
        self.reload()

    def _entry_for(self, entry_id: int) -> Entry | None:
        return self._vault.get_entry(entry_id)

    def _copy_entry_username(self, entry_id: int) -> None:
        entry = self._entry_for(entry_id)
        if entry and entry.username:
            self._copy_text(entry.username, "Username copied", self._copy_username_button)

    def _copy_entry_password(self, entry_id: int) -> None:
        entry = self._entry_for(entry_id)
        if entry and entry.password:
            self._copy_text(entry.password, "Password copied", self._copy_password_button)

    def _copy_username(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry and entry.username:
            self._copy_text(entry.username, "Username copied", self._copy_username_button)

    def _copy_password(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry and entry.password:
            self._copy_text(entry.password, "Password copied", self._copy_password_button)

    def _copy_totp(self) -> None:
        code = self._totp_code.text()
        if code and code != "------":
            self._copy_text(code, "One-time code copied", self._copy_totp_button)

    def _copy_text(self, text: str, message: str, button: IconButton | None) -> None:
        seconds = self._clipboard.timeout_seconds
        self._clipboard.copy_secret(text)
        if button is not None:
            button.set_icon_name("check")
            button.set_color(palette().success)
            timer = QTimer(self)
            timer.setSingleShot(True)

            def restore() -> None:
                button.set_icon_name("copy")
                button.set_color(palette().text_muted)

            timer.timeout.connect(restore)
            timer.start(1400)
            self._copy_timers[id(button)] = timer
        self._notify(
            f"{message}. Clipboard clears in {seconds} seconds.",
            "success",
            progress_ms=seconds * 1000,
        )

    def _open_url(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry is None or not entry.url:
            return
        url = entry.url
        if not url.casefold().startswith(("http://", "https://")):
            url = f"https://{url}"
        QDesktopServices.openUrl(QUrl(url))

    def _toggle_password(self) -> None:
        self._password_visible = not self._password_visible
        self._render_detail()
