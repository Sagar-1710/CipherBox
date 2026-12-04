"""Main vault screen: sidebar, entry list and the document-style detail view."""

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
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import strength_for
from app.core.vault import VaultService
from app.db.models import Entry
from app.services.clipboard import ClipboardService
from app.ui.components import icons
from app.ui.components.avatar import Avatar, color_for
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.dialogs import confirm
from app.ui.components.drawer import Drawer
from app.ui.components.elided import ElidedLabel
from app.ui.components.empty_state import EmptyState
from app.ui.components.entry_row import EntryRow
from app.ui.components.inputs import FieldRow, SearchField, StrengthLine
from app.ui.components.sidebar_item import SidebarItem
from app.ui.components.totp_ring import TotpRing
from app.ui.components.typography import CapsLabel, MonoLabel
from app.ui.components.wordmark import Wordmark
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.motion import duration
from app.ui.theme.tokens import TYPE, WINDOW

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
        self._nav_items: list[SidebarItem] = []
        self._category_items: dict[str, SidebarItem] = {}
        self._drawer: Drawer | None = None
        self._copy_timers: dict[int, QTimer] = {}

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())

        self._splitter = QSplitter(Qt.Horizontal)
        self._splitter.setHandleWidth(1)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.addWidget(self._build_list_panel())
        self._splitter.addWidget(self._build_detail_panel())
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setSizes([WINDOW["list"], 640])
        root.addWidget(self._splitter, 1)

        self._sidebar_animation: QParallelAnimationGroup | None = None

    # ------------------------------------------------------------- sidebar
    def _build_sidebar(self) -> QWidget:
        self._sidebar = QFrame()
        self._sidebar.setObjectName("Sidebar")
        self._sidebar.setMinimumWidth(WINDOW["sidebar_rail"])
        self._sidebar.setMaximumWidth(WINDOW["sidebar"])

        layout = QVBoxLayout(self._sidebar)
        layout.setContentsMargins(12, 16, 12, 14)
        layout.setSpacing(2)

        brand = QHBoxLayout()
        brand.setContentsMargins(6, 0, 4, 0)
        brand.setSpacing(9)
        self._brand_row = brand
        self._logo = QLabel()
        self._logo.setPixmap(icons.logo_pixmap(22))
        brand.addWidget(self._logo, alignment=Qt.AlignHCenter)
        self._wordmark = Wordmark(19)
        brand.addWidget(self._wordmark)
        brand.addStretch(1)
        self._collapse_button = IconButton(
            "chevron-left", 14, palette().muted, "Collapse sidebar"
        )
        self._collapse_button.setFixedSize(26, 26)
        self._collapse_button.clicked.connect(self._toggle_sidebar)
        brand.addWidget(self._collapse_button, alignment=Qt.AlignHCenter)
        layout.addLayout(brand)
        layout.addSpacing(20)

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

        layout.addSpacing(22)
        caption_row = QHBoxLayout()
        caption_row.setContentsMargins(12, 0, 4, 4)
        self._categories_caption = CapsLabel("Categories")
        caption_row.addWidget(self._categories_caption)
        caption_row.addStretch(1)
        self._add_category_button = IconButton("plus", 13, palette().muted, "New category")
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

        self._settings_item = self._nav_item("Settings", "settings")
        self._settings_item.clicked.connect(self._open_settings_tab)
        layout.addWidget(self._settings_item)

        self._account_row = QFrame()
        self._account_row.setObjectName("AccountRow")
        account = QHBoxLayout(self._account_row)
        account.setContentsMargins(8, 12, 6, 10)
        account.setSpacing(9)
        user = getpass.getuser() or "Local user"
        self._user_avatar = Avatar(user, 28)
        account.addWidget(self._user_avatar)
        user_text = QVBoxLayout()
        user_text.setSpacing(0)
        self._user_name = QLabel(user[:16])
        self._user_name.setFont(ui_font(12, QFont.Medium))
        user_text.addWidget(self._user_name)
        status_row = QHBoxLayout()
        status_row.setSpacing(5)
        self._status_mark = QLabel()
        self._status_mark.setFixedSize(5, 5)
        status_row.addWidget(self._status_mark)
        self._user_status = QLabel("Vault unlocked")
        self._user_status.setObjectName("Faint")
        status_row.addWidget(self._user_status)
        status_row.addStretch(1)
        user_text.addLayout(status_row)
        account.addLayout(user_text, 1)
        layout.addWidget(self._account_row)
        layout.addSpacing(8)

        self._lock_button = AppButton("Lock vault", "secondary", None, 16)
        self._lock_button.setMinimumHeight(34)
        self._lock_button.clicked.connect(self.lock_requested.emit)
        layout.addWidget(self._lock_button)

        self._paint_status_mark()
        self._sync_nav_state()
        return self._sidebar

    def _paint_status_mark(self) -> None:
        self._status_mark.setStyleSheet(
            f"background: {palette().success}; border: none; border-radius: 0px;"
        )

    def _nav_item(self, text: str, icon_name: str, checkable: bool = True) -> SidebarItem:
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
                animation.setDuration(duration("panel"))
                animation.setStartValue(start_min if prop == b"minimumWidth" else start_max)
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

        self._collapse_button.set_icon_name("chevron-right" if collapsed else "chevron-left")
        self._collapse_button.setToolTip(
            "Expand sidebar" if collapsed else "Collapse sidebar"
        )

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        if not hasattr(self, "_sidebar"):
            return
        if self.width() < 1080 and not self._collapsed:
            self._auto_collapsed = True
            self._set_sidebar_collapsed(True, animate=False)
        elif self.width() >= 1080 and self._collapsed and self._auto_collapsed:
            self._auto_collapsed = False
            self._set_sidebar_collapsed(False, animate=False)

    def _apply_compact(self, compact: bool) -> None:
        self._brand_row.setDirection(
            QBoxLayout.TopToBottom if compact else QBoxLayout.LeftToRight
        )
        self._brand_row.setSpacing(4 if compact else 9)
        self._brand_row.setContentsMargins(
            0 if compact else 6, 0, 0 if compact else 4, 0
        )
        self._wordmark.setVisible(not compact)
        self._categories_caption.setVisible(not compact)
        self._add_category_button.setVisible(not compact)
        self._user_avatar.setVisible(not compact)
        self._user_name.setVisible(not compact)
        self._user_status.setVisible(not compact)
        self._account_row.setVisible(not compact)
        for item in self._nav_items:
            item.set_compact(compact)
        for item in self._category_items.values():
            item.set_compact(compact)
        self._lock_button.setText("" if compact else "Lock vault")
        self._lock_button.setToolTip("Lock vault" if compact else "")
        self._lock_button.setIcon(
            icons.icon("lock", palette().text, 16) if compact else icons.icon("lock", palette().text, 16)
        )
        if not compact:
            from PySide6.QtGui import QIcon

            self._lock_button.setIcon(QIcon())

    def sync_nav_state(self) -> None:
        self._sync_nav_state()

    def _sync_nav_state(self) -> None:
        self._all_item.setChecked(self._mode == "all" and self._category is None)
        self._favorites_item.setChecked(self._mode == "favorites" and self._category is None)
        self._recent_item.setChecked(self._mode == "recent" and self._category is None)
        for category, item in self._category_items.items():
            item.setChecked(self._category == category)

    # ---------------------------------------------------------- list panel
    def _build_list_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("ListPanel")
        panel.setMinimumWidth(280)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 22, 20, 12)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setSpacing(8)
        self._list_title = QLabel("All items")
        self._list_title.setObjectName("ListTitle")
        self._list_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header.addWidget(self._list_title, 1)
        self._count_label = QLabel("0")
        self._count_label.setFont(ui_font(13))
        self._count_label.setStyleSheet(f"color: {palette().muted};")
        header.addWidget(self._count_label, alignment=Qt.AlignBottom)
        new_button = AppButton("New", "primary", None, 16)
        new_button.setFixedHeight(36)
        new_button.setMinimumWidth(64)
        new_button.clicked.connect(lambda: self.new_entry())
        header.addWidget(new_button, alignment=Qt.AlignTop)
        layout.addLayout(header)
        layout.addSpacing(18)

        self.search = SearchField("Search vault")
        self.search.textChanged.connect(self._on_search)
        layout.addWidget(self.search)
        layout.addSpacing(10)

        tab_row = QHBoxLayout()
        tab_row.setSpacing(0)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        self._tabs: dict[str, QPushButton] = {}
        for label, key in FILTERS:
            tab = QPushButton(label)
            tab.setProperty("kind", "tab")
            tab.setCheckable(True)
            tab.setChecked(key == "all")
            tab.setCursor(Qt.PointingHandCursor)
            tab.setFocusPolicy(Qt.TabFocus)
            tab.clicked.connect(lambda _=False, name=key: self._set_filter(name))
            self._chip_group.addButton(tab)
            tab_row.addWidget(tab)
            self._tabs[key] = tab
        tab_row.addStretch(1)
        layout.addLayout(tab_row)
        layout.addSpacing(6)

        self._list_stack = QStackedWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(0)
        self._rows_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(self._rows_container)
        self._list_stack.addWidget(scroll)

        self._list_empty = EmptyState(
            "empty-vault",
            "Nothing here yet.",
            "",
            "Add an entry",
            None,
            "Import a backup",
            illustration_size=120,
        )
        self._list_empty.action_clicked.connect(self._empty_action)
        self._list_empty.secondary_clicked.connect(self.import_requested.emit)
        self._list_stack.addWidget(self._list_empty)
        layout.addWidget(self._list_stack, 1)

        footer = QLabel("Ctrl+N new    Ctrl+F search    Ctrl+L lock")
        footer.setObjectName("Faint")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        return panel

    # -------------------------------------------------------- detail panel
    def _build_detail_panel(self) -> QWidget:
        self._detail_panel = QWidget()
        self._detail_panel.setObjectName("DetailPanel")
        outer = QVBoxLayout(self._detail_panel)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._detail_stack = QStackedWidget()
        self._detail_stack.addWidget(self._build_detail_empty())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        holder = QWidget()
        holder_layout = QHBoxLayout(holder)
        holder_layout.setContentsMargins(36, 28, 36, 28)
        holder_layout.setSpacing(0)

        content = QWidget()
        content.setMaximumWidth(WINDOW["detail_max"])
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignTop)

        header = QHBoxLayout()
        header.setSpacing(16)
        self._avatar = Avatar("?", 56)
        header.addWidget(self._avatar, alignment=Qt.AlignTop)

        # A widget (not a bare layout) so the header can stretch it: a nested
        # QVBoxLayout is capped at its children's hints and collapses the title.
        identity_widget = QWidget()
        identity_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        identity = QVBoxLayout(identity_widget)
        identity.setContentsMargins(0, 0, 0, 0)
        identity.setSpacing(4)
        self._name = ElidedLabel("")
        self._name.setObjectName("EntryTitle")
        self._name.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        identity.addWidget(self._name)
        self._category_text = QLabel("")
        self._category_text.setFont(ui_font(12))
        self._category_text.setStyleSheet(f"color: {palette().muted};")
        identity.addWidget(self._category_text)
        header.addWidget(identity_widget, 1)

        self._favorite_button = IconButton("star", 17, palette().muted, "Favorite")
        self._favorite_button.clicked.connect(self._toggle_favorite)
        header.addWidget(self._favorite_button, alignment=Qt.AlignTop)

        edit_button = IconButton("edit", 17, palette().muted, "Edit entry")
        edit_button.clicked.connect(self.edit_entry)
        header.addWidget(edit_button, alignment=Qt.AlignTop)

        delete_button = IconButton("trash", 17, palette().muted, "Delete entry")
        delete_button.clicked.connect(self.delete_entry)
        header.addWidget(delete_button, alignment=Qt.AlignTop)
        layout.addLayout(header)
        layout.addSpacing(22)

        # Username
        self._username_value = self._value_label()
        self._username_row = FieldRow("Username", self._username_value)
        self._copy_username_action = self._username_row.add_action(
            "Copy", self._copy_username, "Copy username"
        )
        layout.addWidget(self._username_row)

        # Password
        self._password_value = self._value_label(mono=True, size=TYPE["mono"])
        self._password_row = FieldRow("Password", self._password_value)
        self._eye_action = self._password_row.add_action(
            "Show", self._toggle_password, "Show password"
        )
        self._copy_password_action = self._password_row.add_action(
            "Copy", self._copy_password, "Copy password"
        )
        self._strength = StrengthLine()
        self._password_row.layout().addWidget(self._strength)
        layout.addWidget(self._password_row)

        # Website
        self._website_value = self._value_label()
        self._website_row = FieldRow("Website", self._website_value)
        self._open_action = self._website_row.add_action(
            "Open", self._open_url, "Open website"
        )
        layout.addWidget(self._website_row)

        # Notes
        self._notes_value = self._value_label(wrap=True)
        self._notes_row = FieldRow("Notes", self._notes_value)
        layout.addWidget(self._notes_row)

        # One-time password
        self._totp_row = FieldRow("One-time password")
        totp_line = QHBoxLayout()
        totp_line.setContentsMargins(0, 0, 0, 0)
        totp_line.setSpacing(12)
        self._totp_code = MonoLabel("------", 24)
        totp_line.addWidget(self._totp_code)
        totp_line.addStretch(1)
        self._totp_ring = TotpRing(30)
        self._totp_ring.code_changed.connect(self._on_totp_code)
        totp_line.addWidget(self._totp_ring)
        totp_line.addStretch(1)
        totp_holder = QWidget()
        totp_holder.setLayout(totp_line)
        self._totp_row.layout().addWidget(totp_holder)
        self._copy_totp_action = self._totp_row.add_action(
            "Copy", self._copy_totp, "Copy one-time code"
        )
        self._totp_row.hide()
        layout.addWidget(self._totp_row)

        layout.addSpacing(16)
        self._meta_label = QLabel("")
        self._meta_label.setObjectName("Faint")
        self._meta_label.setWordWrap(True)
        layout.addWidget(self._meta_label)
        layout.addStretch(1)

        # Stretch lets the document column reach its 560 px reading width;
        # the max width keeps the leftover space on the right, so the text
        # column stays left aligned instead of stretching across the panel.
        holder_layout.setAlignment(Qt.AlignTop)
        holder_layout.addWidget(content, 1)
        scroll.setWidget(holder)
        self._detail_stack.addWidget(scroll)
        outer.addWidget(self._detail_stack)
        return self._detail_panel

    def _build_detail_empty(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(0)
        layout.addStretch(1)

        illustration = QLabel()
        illustration.setAlignment(Qt.AlignCenter)
        illustration.setPixmap(icons.illustration_pixmap("no-selection", 120))
        layout.addWidget(illustration)

        line = QLabel("Select an entry.")
        line.setObjectName("Faint")
        line.setAlignment(Qt.AlignCenter)
        layout.addWidget(line)
        layout.addStretch(1)
        return page

    def _value_label(
        self,
        mono: bool = False,
        size: int = TYPE["value"],
        wrap: bool = False,
    ) -> QLabel:
        label: QLabel = QLabel("") if wrap else ElidedLabel("")
        label.setObjectName("Muted" if wrap else "Value")
        label.setTextFormat(Qt.PlainText)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        if wrap:
            label.setWordWrap(True)
            label.setFont(ui_font(13))
            label.setStyleSheet(f"color: {palette().secondary};")
        if mono:
            from app.ui.theme import mono_font

            label.setFont(mono_font(size))
        return label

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
        self._tabs["all"].setChecked(True)
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._clear_rows()
        self._clear_categories()
        self._totp_ring.stop()
        self._totp_row.hide()
        if self._drawer is not None:
            self._drawer.hide()
        self._list_title.setText("All items")
        self._count_label.setText("0")
        self._detail_stack.setCurrentIndex(0)
        self._sync_nav_state()

    def refresh_theme(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(22))
        self._wordmark.update()
        self._paint_status_mark()
        self._count_label.setStyleSheet(f"color: {palette().muted};")
        self._category_text.setStyleSheet(f"color: {palette().muted};")
        self._user_status.setStyleSheet(f"color: {palette().muted};")
        if self._vault.is_unlocked:
            self.reload()
        else:
            self.update()

    def refresh_icon(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(22))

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
            item = SidebarItem(
                category,
                dot_color=color_for(category),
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
        for entry in entries:
            header = "Favorites" if entry.favorite else (entry.site or "#")[0].upper()
            if header != current_header:
                current_header = header
                label = CapsLabel(header)
                label.setContentsMargins(16, 14, 0, 6)
                self._rows_layout.addWidget(label)
            row = EntryRow(
                entry,
                selected=entry.id == self._selected_id,
                parent=self._rows_container,
            )
            row.clicked.connect(self._select_entry)
            self._rows_layout.addWidget(row)
        self._rows_layout.addStretch(1)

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
        self._list_title.setText(
            self._list_title.fontMetrics().elidedText(
                title, Qt.ElideRight, max(80, self._list_title.width() - 8)
            )
        )

        if entries:
            self._list_stack.setCurrentIndex(0)
        else:
            if self._vault.count() == 0:
                self._list_empty.set_content(
                    "empty-vault", "Nothing here yet.", "", "Add an entry"
                )
                self._list_empty.secondary.setVisible(True)
            elif self.search.text():
                self._list_empty.set_content(
                    "no-results", "No results.", "", "Clear search"
                )
                self._list_empty.secondary.setVisible(False)
            else:
                self._list_empty.set_content(
                    "no-results", "No results.", "", "Show everything"
                )
                self._list_empty.secondary.setVisible(False)
            self._list_stack.setCurrentIndex(1)

        self._render_detail()

    def _empty_action(self) -> None:
        if self._vault.count() == 0:
            self.new_entry()
            return
        if self.search.text():
            self.search.clear()
            return
        self._filter = "all"
        self._tabs["all"].setChecked(True)
        self._mode = "all"
        self._category = None
        self._sync_nav_state()
        self._refresh_list()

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
        self._category_text.setText(entry.category)
        self._username_value.setText(entry.username or "Not set")
        self._notes_value.setText(entry.notes or "No notes.")
        self._meta_label.setText(
            f"Created {_format_timestamp(entry.created_at)}"
            f"    Last modified {_format_timestamp(entry.updated_at)}"
        )

        self._website_value.setText(entry.url or "Not set")
        self._open_action.setVisible(bool(entry.url))
        self._website_row.setToolTip(entry.url)

        self._favorite_button.set_color(
            palette().accent if entry.favorite else palette().muted
        )
        self._favorite_button.set_icon_name("star-filled" if entry.favorite else "star")
        self._favorite_button.setToolTip(
            "Remove from favorites" if entry.favorite else "Add to favorites"
        )

        self._password_value.setText(
            entry.password if self._password_visible else "\u2022" * 10
        )
        self._password_value.setToolTip("")
        self._eye_action.setText("Hide" if self._password_visible else "Show")
        self._copy_username_action.setEnabled(bool(entry.username))
        self._copy_password_action.setEnabled(bool(entry.password))
        self._eye_action.setEnabled(bool(entry.password))
        self._strength.setVisible(bool(entry.password))
        self._strength.set_password(entry.password)

        if entry.totp_secret:
            self._totp_row.show()
            self._totp_ring.set_secret(entry.totp_secret)
        else:
            self._totp_row.hide()
            self._totp_ring.stop()

    def _on_totp_code(self, code: str) -> None:
        self._totp_code.setText(code or "------")

    # ------------------------------------------------------------ filters
    def _on_search(self, _text: str) -> None:
        self._refresh_list()

    def _set_filter(self, kind: str) -> None:
        self._filter = kind
        self._tabs[kind].setChecked(True)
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
        self._notify("Entry saved" if created else "Changes saved", "success")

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
            f"{entry.site} and its encrypted data will be removed. This cannot be undone.",
            confirm_text="Delete entry",
        ):
            return
        self._vault.delete_entry(entry.id)
        self._selected_id = None
        self.reload()
        self._notify("Entry deleted", "warning")

    def _add_category(self) -> None:
        from app.ui.components.dialogs import prompt_text

        name = prompt_text(
            self.window(),
            "New category",
            "Name the category. Add an entry to keep it.",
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

    def _copy_entry_username(self, entry_id: int) -> None:
        entry = self._vault.get_entry(entry_id)
        if entry and entry.username:
            self._copy_text(entry.username, "Username copied", self._copy_username_action)

    def _copy_entry_password(self, entry_id: int) -> None:
        entry = self._vault.get_entry(entry_id)
        if entry and entry.password:
            self._copy_text(entry.password, "Password copied", self._copy_password_action)

    def _copy_username(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry and entry.username:
            self._copy_text(entry.username, "Username copied", self._copy_username_action)

    def _copy_password(self) -> None:
        entry = self._vault.get_entry(self._selected_id) if self._selected_id else None
        if entry and entry.password:
            self._copy_text(entry.password, "Password copied", self._copy_password_action)

    def _copy_totp(self) -> None:
        code = self._totp_code.text()
        if code and code != "------":
            self._copy_text(code, "Code copied", self._copy_totp_action)

    def _copy_text(self, text: str, message: str, button: QPushButton | None) -> None:
        seconds = self._clipboard.timeout_seconds
        self._clipboard.copy_secret(text)
        if button is not None:
            self._flash(button, "Copied")
        self._notify(
            f"{message}. Clipboard clears in {seconds} seconds.",
            "success",
            progress_ms=seconds * 1000,
        )

    def _flash(self, button: QPushButton, done_text: str) -> None:
        """Show a short confirmation on a text action."""
        original = button.property("originalText") or button.text()
        button.setProperty("originalText", original)
        button.setText(done_text)
        timer = QTimer(self)
        timer.setSingleShot(True)

        def restore() -> None:
            try:
                button.setText(str(button.property("originalText") or original))
            except RuntimeError:
                pass

        timer.timeout.connect(restore)
        timer.start(1500)
        self._copy_timers[id(button)] = timer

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
