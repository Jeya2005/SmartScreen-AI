# ui/codyhouse/overlays/dialog_v2.py
"""CodyHouse Enhanced Dialog Component for Streamlit.

A custom component for modal dialogs with focus trapping,
accessible keyboard navigation, and rich content support.
Uses st.components.v1.html() with bi-directional communication via postMessage.
"""

from __future__ import annotations

import streamlit as st
import json
from typing import Optional, Literal
from dataclasses import dataclass, field


# ─── Type Definitions ────────────────────────────────────────────────────────

DialogSize = Literal["sm", "md", "lg", "xl", "full"]
IconVariant = Literal["primary", "success", "warning", "error", "info"]
ActionVariant = Literal["primary", "secondary", "ghost", "danger"]


@dataclass
class DialogAction:
    """An action button in the dialog footer."""
    label: str
    key: str = ""
    variant: ActionVariant = "secondary"
    icon: Optional[str] = None
    disabled: bool = False
    keep_open: bool = False  # Keep dialog open after action


@dataclass
class DialogProps:
    """Properties for the dialog."""
    title: str
    content: str = ""
    subtitle: Optional[str] = None
    icon: Optional[str] = None
    icon_variant: IconVariant = "primary"
    size: DialogSize = "md"
    show_close: bool = True
    close_on_overlay_click: bool = True
    close_on_escape: bool = True
    footer_actions: list[DialogAction] = field(default_factory=list)
    focus_trap: bool = True


# ─── HTML Template ──────────────────────────────────────────────────────────

_DIALOG_HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        * { box-sizing: border-box; }
        
        .ch-dialog-overlay {
            position: fixed;
            inset: 0;
            background: var(--ch-color-overlay, rgba(0,0,0,0.5));
            backdrop-filter: blur(2px);
            z-index: var(--ch-z-modal-backdrop, 300);
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 24px;
            animation: ch-dialog-fade-in 0.2s ease forwards;
        }
        
        @keyframes ch-dialog-fade-in {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        
        .ch-dialog {
            position: relative;
            width: 100%;
            max-width: %MAX_WIDTH%;
            max-height: 90vh;
            background: var(--ch-color-surface, #1E2130);
            border: 1px solid var(--ch-color-border, #334155);
            border-radius: var(--ch-radius-xl, 16px);
            box-shadow: var(--ch-shadow-xl, 0 20px 25px -5px rgba(0,0,0,0.1), 0 8px 10px -6px rgba(0,0,0,0.1));
            overflow: hidden;
            animation: ch-dialog-slide-up 0.3s ease forwards;
            font-family: var(--ch-font-family, 'Inter', system-ui, sans-serif);
        }
        
        @keyframes ch-dialog-slide-up {
            from { opacity: 0; transform: translateY(20px) scale(0.95); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }
        
        /* Header */
        .ch-dialog__header {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 16px;
            padding: 20px 24px;
            border-bottom: 1px solid var(--ch-color-border, #334155);
        }
        
        .ch-dialog__title-group {
            flex: 1;
            min-width: 0;
        }
        
        .ch-dialog__icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            width: 40px;
            height: 40px;
            border-radius: 12px;
            margin-right: 12px;
            color: white;
        }
        
        .ch-dialog__icon--primary { background: var(--ch-color-primary, #60A5FA); }
        .ch-dialog__icon--success { background: var(--ch-color-success, #34D399); }
        .ch-dialog__icon--warning { background: var(--ch-color-warning, #FBBF24); }
        .ch-dialog__icon--error { background: var(--ch-color-error, #F87171); }
        .ch-dialog__icon--info { background: var(--ch-color-info, #60A5FA); }
        
        .ch-dialog__title {
            font-size: 18px;
            font-weight: 600;
            color: var(--ch-color-text, #F1F5F9);
            margin: 0 0 4px 0;
            line-height: 1.3;
        }
        
        .ch-dialog__subtitle {
            font-size: 13px;
            color: var(--ch-color-text-muted, #94A3B8);
            margin: 0;
            line-height: 1.5;
        }
        
        .ch-dialog__close {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: transparent;
            border: none;
            color: var(--ch-color-text-muted, #94A3B8);
            cursor: pointer;
            transition: all 150ms ease;
            margin-top: -4px;
            margin-right: -4px;
        }
        
        .ch-dialog__close:hover {
            background: var(--ch-color-surface-hover, #272A3A);
            color: var(--ch-color-text, #F1F5F9);
        }
        
        .ch-dialog__close:focus-visible {
            outline: 2px solid var(--st-primary-color, #60A5FA);
            outline-offset: 2px;
        }
        
        /* Content */
        .ch-dialog__content {
            padding: 24px;
            max-height: calc(90vh - 140px);
            overflow-y: auto;
        }
        
        .ch-dialog__body {
            font-size: 14px;
            color: var(--ch-color-text, #F1F5F9);
            line-height: 1.6;
        }
        
        .ch-dialog__body p {
            margin: 0 0 16px 0;
        }
        
        .ch-dialog__body p:last-child {
            margin-bottom: 0;
        }
        
        /* Footer */
        .ch-dialog__footer {
            display: flex;
            align-items: center;
            justify-content: flex-end;
            gap: 12px;
            padding: 16px 24px;
            border-top: 1px solid var(--ch-color-border, #334155);
            background: var(--ch-color-surface-hover, #272A3A);
            flex-wrap: wrap;
        }
        
        .ch-dialog__footer-start {
            margin-right: auto;
        }
        
        /* Button */
        .ch-dialog__btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 10px 20px;
            font-family: inherit;
            font-size: 13px;
            font-weight: 500;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            transition: all 150ms ease;
            white-space: nowrap;
        }
        
        .ch-dialog__btn:focus-visible {
            outline: 2px solid var(--st-primary-color, #60A5FA);
            outline-offset: 2px;
        }
        
        .ch-dialog__btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .ch-dialog__btn--primary {
            background: var(--ch-color-primary, #60A5FA);
            color: white;
        }
        
        .ch-dialog__btn--primary:hover:not(:disabled) {
            background: var(--ch-color-primary-hover, #3B82F6);
        }
        
        .ch-dialog__btn--secondary {
            background: var(--ch-color-surface, #1E2130);
            color: var(--ch-color-text, #F1F5F9);
            border: 1px solid var(--ch-color-border, #334155);
        }
        
        .ch-dialog__btn--secondary:hover:not(:disabled) {
            background: var(--ch-color-surface-hover, #272A3A);
            border-color: var(--ch-color-border-strong, #475569);
        }
        
        .ch-dialog__btn--ghost {
            background: transparent;
            color: var(--ch-color-text-muted, #94A3B8);
        }
        
        .ch-dialog__btn--ghost:hover:not(:disabled) {
            background: var(--ch-color-surface, #1E2130);
            color: var(--ch-color-text, #F1F5F9);
        }
        
        .ch-dialog__btn--danger {
            background: var(--ch-color-error, #F87171);
            color: white;
        }
        
        .ch-dialog__btn--danger:hover:not(:disabled) {
            background: #EF4444;
        }
        
        .ch-dialog__btn__icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
        }
        
        /* Reduced motion */
        @media (prefers-reduced-motion: reduce) {
            .ch-dialog-overlay,
            .ch-dialog {
                animation: none !important;
            }
        }
    </style>
</head>
<body>
    <div id="root"></div>
    
    <script>
        let componentState = %STATE_JSON%;
        let focusableElements = [];
        let previousActiveElement = null;
        
        const root = document.getElementById('root');
        
        // Create dialog element
        function createDialog() {
            if (root.querySelector('.ch-dialog-overlay')) {
                root.innerHTML = '';
            }
            
            if (!componentState.isOpen) return;
            
            const overlay = document.createElement('div');
            overlay.className = 'ch-dialog-overlay';
            overlay.addEventListener('click', (e) => {
                if (e.target === overlay && componentState.closeOnOverlayClick) {
                    handleClose('overlay');
                }
            });
            
            const dialog = document.createElement('div');
            dialog.className = `ch-dialog ch-dialog--${componentState.size}`;
            dialog.setAttribute('role', 'dialog');
            dialog.setAttribute('aria-modal', 'true');
            dialog.setAttribute('aria-labelledby', 'ch-dialog-title');
            
            // Header
            const header = document.createElement('div');
            header.className = 'ch-dialog__header';
            
            const titleGroup = document.createElement('div');
            titleGroup.className = 'ch-dialog__title-group';
            
            if (componentState.icon) {
                const iconEl = document.createElement('div');
                iconEl.className = `ch-dialog__icon ch-dialog__icon--${componentState.iconVariant}`;
                iconEl.innerHTML = componentState.icon;
                titleGroup.appendChild(iconEl);
            }
            
            const titleEl = document.createElement('h2');
            titleEl.id = 'ch-dialog-title';
            titleEl.className = 'ch-dialog__title';
            titleEl.textContent = componentState.title;
            titleGroup.appendChild(titleEl);
            
            if (componentState.subtitle) {
                const subtitleEl = document.createElement('p');
                subtitleEl.className = 'ch-dialog__subtitle';
                subtitleEl.textContent = componentState.subtitle;
                titleGroup.appendChild(subtitleEl);
            }
            
            header.appendChild(titleGroup);
            
            if (componentState.showClose) {
                const closeBtn = document.createElement('button');
                closeBtn.className = 'ch-dialog__close';
                closeBtn.type = 'button';
                closeBtn.setAttribute('aria-label', 'Close dialog');
                closeBtn.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';
                closeBtn.addEventListener('click', () => handleClose('close-button'));
                header.appendChild(closeBtn);
            }
            
            dialog.appendChild(header);
            
            // Content
            const content = document.createElement('div');
            content.className = 'ch-dialog__content';
            
            if (componentState.content) {
                const body = document.createElement('div');
                body.className = 'ch-dialog__body';
                body.innerHTML = componentState.content;
                content.appendChild(body);
            }
            
            dialog.appendChild(content);
            
            // Footer
            if (componentState.footerActions.length > 0) {
                const footer = document.createElement('div');
                footer.className = 'ch-dialog__footer';
                
                componentState.footerActions.forEach((action, index) => {
                    const btn = document.createElement('button');
                    btn.className = `ch-dialog__btn ch-dialog__btn--${action.variant || 'secondary'}`;
                    btn.type = 'button';
                    btn.disabled = action.disabled || false;
                    
                    if (action.icon) {
                        const iconEl = document.createElement('span');
                        iconEl.className = 'ch-dialog__btn__icon';
                        iconEl.innerHTML = action.icon;
                        btn.appendChild(iconEl);
                    }
                    
                    const labelEl = document.createElement('span');
                    labelEl.textContent = action.label;
                    btn.appendChild(labelEl);
                    
                    btn.addEventListener('click', () => handleAction(action, index));
                    footer.appendChild(btn);
                });
                
                dialog.appendChild(footer);
            }
            
            overlay.appendChild(dialog);
            root.appendChild(overlay);
            
            // Focus management
            setTimeout(() => {
                setupFocusTrap(dialog);
                focusFirstElement(dialog);
            }, 0);
        }
        
        // Focus trap
        function setupFocusTrap(dialog) {
            focusableElements = Array.from(dialog.querySelectorAll(
                'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
            )).filter(el => !el.disabled && el.offsetParent !== null);
            
            if (componentState.focusTrap && focusableElements.length > 0) {
                dialog.addEventListener('keydown', handleTabKey);
            }
        }
        
        function handleTabKey(e) {
            if (e.key !== 'Tab') return;
            
            const firstElement = focusableElements[0];
            const lastElement = focusableElements[focusableElements.length - 1];
            
            if (e.shiftKey) {
                if (document.activeElement === firstElement) {
                    e.preventDefault();
                    lastElement.focus();
                }
            } else {
                if (document.activeElement === lastElement) {
                    e.preventDefault();
                    firstElement.focus();
                }
            }
        }
        
        function focusFirstElement(dialog) {
            const autofocus = dialog.querySelector('[autofocus]');
            if (autofocus) {
                autofocus.focus();
            } else if (focusableElements.length > 0) {
                focusableElements[0].focus();
            }
        }
        
        function handleClose(source) {
            componentState.isOpen = false;
            sendUpdate({ action: 'close', source });
            render();
        }
        
        function handleAction(action, index) {
            if (action.disabled) return;
            
            sendUpdate({ action: 'click', actionKey: action.key || index, actionLabel: action.label });
            
            if (!action.keepOpen) {
                componentState.isOpen = false;
            }
            render();
        }
        
        function sendUpdate(data) {
            window.parent.postMessage({
                type: 'streamlit:setComponentValue',
                key: 'ch-dialog-v2',
                value: { ...data, isOpen: componentState.isOpen }
            }, '*');
        }
        
        function render() {
            if (componentState.isOpen) {
                createDialog();
            } else {
                root.innerHTML = '';
            }
        }
        
        // Listen for messages from Streamlit
        window.addEventListener('message', (event) => {
            if (!event.data) return;
            
            if (event.data.type === 'streamlit:render') {
                const data = event.data.args;
                Object.assign(componentState, data);
                render();
            }
        });
        
        // Global open/close functions for external use
        window.openDialog_v2 = function(props) {
            componentState.isOpen = true;
            Object.assign(componentState, props);
            render();
        };
        
        window.closeDialog_v2 = function() {
            componentState.isOpen = false;
            render();
        };
        
        // Initial render
        render();
    </script>
</body>
</html>
"""


# ─── Public API ──────────────────────────────────────────────────────────────

def dialog_v2(
    props: DialogProps,
    open: bool = False,
    key: Optional[str] = None,
) -> dict:
    """Render an enhanced dialog with bi-directional communication.
    
    Args:
        props: DialogProps object with all dialog configuration
        open: Whether dialog is open
        key: Unique key for Streamlit
    
    Returns:
        Dict with keys: is_open, action (if button clicked), source (close source)
    
    Example:
        result = dialog_v2(DialogProps(
            title="Confirm Delete",
            subtitle="This action cannot be undone",
            content="<p>Are you sure you want to delete this item?</p>",
            icon="warning",
            icon_variant="warning",
            size="md",
            footer_actions=[
                DialogAction("Cancel", key="cancel", variant="secondary"),
                DialogAction("Delete", key="confirm", variant="danger"),
            ]
        ), open=st.session_state.show_delete_dialog)
        
        if result.get("action") == "confirm":
            # Handle delete
            pass
    """
    # Prepare data for frontend
    dialog_data = {
        "isOpen": open,
        "title": props.title,
        "content": props.content,
        "subtitle": props.subtitle,
        "icon": props.icon,
        "iconVariant": props.icon_variant,
        "size": props.size,
        "showClose": props.show_close,
        "closeOnOverlayClick": props.close_on_overlay_click,
        "closeOnEscape": props.close_on_escape,
        "footerActions": [
            {
                "label": a.label,
                "key": a.key,
                "variant": a.variant,
                "icon": a.icon,
                "disabled": a.disabled,
                "keepOpen": a.keep_open,
            }
            for a in props.footer_actions
        ],
        "focusTrap": props.focus_trap,
    }
    
    # Inject HTML template with substituted values
    state_key = f"_ch_dialog_state_{key or 'default'}"
    if state_key not in st.session_state:
        st.session_state[state_key] = {"isOpen": False, "action": None, "source": None}
    
    # Prepare the HTML with substituted values
    html = _DIALOG_HTML_TEMPLATE.replace(
        '%MAX_WIDTH%', {
            "sm": "400px",
            "md": "600px",
            "lg": "800px",
            "xl": "1000px",
            "full": "calc(100% - 48px)",
        }.get(props.size, "600px")
    ).replace(
        '%STATE_JSON%', json.dumps({
            "isOpen": open,
            "title": props.title,
            "content": props.content,
            "subtitle": props.subtitle or "",
            "icon": props.icon or "",
            "iconVariant": props.icon_variant,
            "size": props.size,
            "showClose": props.show_close,
            "closeOnOverlayClick": props.close_on_overlay_click,
            "closeOnEscape": props.close_on_escape,
            "footerActions": [
                {
                    "label": a.label,
                    "key": a.key,
                    "variant": a.variant,
                    "icon": a.icon or "",
                    "disabled": a.disabled,
                    "keepOpen": a.keep_open,
                }
                for a in props.footer_actions
            ],
            "focusTrap": props.focus_trap,
            "closeOnOverlayClick": props.close_on_overlay_click,
            "closeOnEscape": props.close_on_escape,
            "showClose": props.show_close,
        })
    )
    
    # Render component
    result = st.components.v1.html(
        _DIALOG_HTML_TEMPLATE.replace(
            '%MAX_WIDTH%', {
                "sm": "400px",
                "md": "600px",
                "lg": "800px",
                "xl": "1000px",
                "full": "calc(100% - 48px)",
            }.get(props.size, "600px")
        ).replace(
            '%STATE_JSON%', json.dumps({
                "isOpen": open,
                "title": props.title,
                "content": props.content,
                "subtitle": props.subtitle or "",
                "icon": props.icon or "",
                "iconVariant": props.icon_variant,
                "size": props.size,
                "showClose": props.show_close,
                "closeOnOverlayClick": props.close_on_overlay_click,
                "closeOnEscape": props.close_on_escape,
                "footerActions": [
                    {
                        "label": a.label,
                        "key": a.key,
                        "variant": a.variant,
                        "icon": a.icon or "",
                        "disabled": a.disabled,
                        "keepOpen": a.keep_open,
                    }
                    for a in props.footer_actions
                ],
                "focusTrap": props.focus_trap,
                "closeOnOverlayClick": props.close_on_overlay_click,
                "closeOnEscape": props.close_on_escape,
                "showClose": props.show_close,
            })
        ),
        height=0,
        scrolling=False,
        key=key,
    )
    
    return st.session_state.get(state_key, {"isOpen": False, "action": None, "source": None})


def show_dialog(
    title: str,
    content: str,
    subtitle: str = "",
    icon: str = "",
    icon_variant: IconVariant = "primary",
    size: DialogSize = "md",
    actions: list[DialogAction] = None,
    key: str = "default",
) -> dict:
    """Convenience function to show a dialog with state management.
    
    Usage:
        # In your component/page:
        show_dialog_state = st.session_state.get("show_dialog_state", False)
        
        result = show_dialog(
            title="Confirm",
            content="Are you sure?",
            actions=[
                DialogAction("Cancel", "cancel", "secondary"),
                DialogAction("Confirm", "confirm", "primary"),
            ],
            key="confirm_dialog",
        )
        
        if result["action"] == "confirm":
            # Handle confirmation
            st.session_state.show_dialog_state = False
            st.rerun()
    """
    if "dialog_states" not in st.session_state:
        st.session_state.dialog_states = {}
    
    state_key = f"dialog_{key}"
    if state_key not in st.session_state.dialog_states:
        st.session_state.dialog_states[state_key] = False
    
    is_open = st.session_state.dialog_states[state_key]
    
    props = DialogProps(
        title=title,
        content=content,
        subtitle=subtitle,
        icon=icon,
        icon_variant=icon_variant,
        size=size,
        footer_actions=actions or [],
    )
    
    result = dialog_v2(props, open=is_open, key=f"dialog_v2_{key}")
    
    # Update state
    st.session_state.dialog_states[state_key] = result.get("isOpen", False)
    
    return result