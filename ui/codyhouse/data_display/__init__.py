# ui/codyhouse/data_display/__init__.py
"""Data Display components package."""

from ui.codyhouse.data_display.avatar import avatar, avatar_group
from ui.codyhouse.data_display.badge import badge, BadgeVariant
from ui.codyhouse.data_display.chips import chips, skill_chips, ChipGroup, ChipVariant, Chip
from ui.codyhouse.data_display.chips_v2 import chips_v2, simple_chips_v2
from ui.codyhouse.data_display.accordion import accordion, simple_accordion, AccordionItem, AccordionVariant, AccordionMode
from ui.codyhouse.data_display.tabs import tabs, simple_tabs, TabItem, TabsVariant, TabsOrientation
from ui.codyhouse.data_display.collapse import collapse, simple_collapse, CollapseVariant

__all__ = [
    "avatar",
    "avatar_group",
    "badge",
    "BadgeVariant",
    "chips",
    "skill_chips",
    "ChipGroup",
    "ChipVariant",
    "Chip",
    "accordion",
    "simple_accordion",
    "AccordionItem",
    "AccordionVariant",
    "AccordionMode",
    "tabs",
    "simple_tabs",
    "TabItem",
    "TabsVariant",
    "TabsOrientation",
    "collapse",
    "simple_collapse",
    "CollapseVariant",
    "chips_v2",
    "simple_chips_v2",
]