"""Centralized color palette, typography, and QSS stylesheet definitions."""

# Reference color palette
APP_BG = "#F8F9FF"
SIDEBAR_BG = "#F0F4FF"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#DCE5F5"
PRIMARY_BLUE = "#0EA5E9"
PRIMARY_BLUE_HOVER = "#0284C7"
PRIMARY_BLUE_LIGHT = "#DCEEFF"
PRIMARY_TEXT = "#0F172A"
SECONDARY_TEXT = "#475569"
MUTED_TEXT = "#64748B"
SECONDARY_TEAL = "#14B8A6"
SUCCESS_GREEN = "#10B981"
ERROR_RED = "#EF4444"
ERROR_BG = "#FEF2F2"
DIVIDER_COLOR = "#E2E8F0"
PLACEHOLDER_BG = "#F8FAFC"
PLACEHOLDER_TRACK = "#E2E8F0"

FONT_FAMILY = "Segoe UI"

APP_STYLESHEET = f"""
QMainWindow, QWidget#RootContainer {{
    background-color: {APP_BG};
    color: {PRIMARY_TEXT};
    font-family: "{FONT_FAMILY}", "Inter", Arial, sans-serif;
}}

QFrame#Sidebar {{
    background-color: {SIDEBAR_BG};
    border-right: 1px solid {CARD_BORDER};
}}

QLabel#SidebarTitle {{
    color: {PRIMARY_TEXT};
    font-size: 15px;
    font-weight: 700;
}}

QPushButton#NavButton {{
    background-color: transparent;
    color: {SECONDARY_TEXT};
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 14px;
    font-weight: 500;
}}

QPushButton#NavButton:hover {{
    background-color: #E5EEFF;
    color: {PRIMARY_TEXT};
}}

QPushButton#NavButton[active="true"] {{
    background-color: {PRIMARY_BLUE_LIGHT};
    color: #0369A1;
    font-weight: 600;
}}

QLabel#PageTitle {{
    color: {PRIMARY_TEXT};
    font-size: 26px;
    font-weight: 700;
}}

QLabel#PageSubtitle {{
    color: {MUTED_TEXT};
    font-size: 13.5px;
    font-weight: 400;
}}

QPushButton#PrimaryButton {{
    background-color: {PRIMARY_BLUE};
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13.5px;
    font-weight: 600;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {PRIMARY_BLUE_HOVER};
}}

QPushButton#PrimaryButton:pressed {{
    background-color: #0369A1;
}}

QPushButton#SecondaryButton {{
    background-color: {CARD_BG};
    color: {PRIMARY_TEXT};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13.5px;
    font-weight: 600;
}}

QPushButton#SecondaryButton:hover {{
    background-color: #F1F5F9;
    border-color: #CBD5E1;
}}

QPushButton#SecondaryButton:pressed {{
    background-color: #E2E8F0;
}}

QFrame#Card {{
    background-color: {CARD_BG};
    border: 1px solid {CARD_BORDER};
    border-radius: 12px;
}}

QLabel#CardTitle {{
    color: {PRIMARY_TEXT};
    font-size: 15px;
    font-weight: 700;
}}

QLabel#SectionTitle {{
    color: {PRIMARY_TEXT};
    font-size: 14px;
    font-weight: 700;
}}

QLabel#MetadataLabel {{
    color: {SECONDARY_TEXT};
    font-size: 12.5px;
    font-weight: 500;
}}

QLabel#MetricTitle {{
    color: {SECONDARY_TEXT};
    font-size: 12.5px;
    font-weight: 500;
}}

QLabel#MetricValue {{
    color: {PRIMARY_TEXT};
    font-size: 22px;
    font-weight: 700;
}}

QFrame#StatusBar {{
    background-color: {SIDEBAR_BG};
    border-top: 1px solid {CARD_BORDER};
}}

QLabel#StatusText {{
    color: {SECONDARY_TEXT};
    font-size: 12.5px;
    font-weight: 500;
}}

QLabel#StatusText[state="error"] {{
    color: {ERROR_RED};
    font-weight: 600;
}}
"""
