# Modular Builder Architecture

This parallel builder implementation is intentionally isolated from the current production Website Builder.

Scope:

- No existing Flask route has been changed.
- No existing save, publish, preview, version, auth, or database logic has been changed.
- No production builder template, stylesheet, or JavaScript file has been overwritten.

New template entrypoint:

- `templates/admin_website_builder_modular.html`

New Jinja partials:

- `templates/builder_modular/_builder_shell.html`
- `templates/builder_modular/_top_toolbar.html`
- `templates/builder_modular/_left_sidebar.html`
- `templates/builder_modular/_page_navigator.html`
- `templates/builder_modular/_layers_panel.html`
- `templates/builder_modular/_assets_panel.html`
- `templates/builder_modular/_components_panel.html`
- `templates/builder_modular/_canvas_workspace.html`
- `templates/builder_modular/_preview_frame.html`
- `templates/builder_modular/_selection_overlay.html`
- `templates/builder_modular/_selection_toolbar.html`
- `templates/builder_modular/_right_inspector.html`
- `templates/builder_modular/_property_accordion.html`
- `templates/builder_modular/_builder_bootstrap_state.html`
- `templates/builder_modular/_bottom_status_bar.html`

New JavaScript modules:

- `static/js/builder_modular/builder-bootstrap.js`
- `static/js/builder_modular/builder-core.js`
- `static/js/builder_modular/builder-store.js`
- `static/js/builder_modular/builder-dom.js`
- `static/js/builder_modular/builder-api.js`
- `static/js/builder_modular/builder-pages.js`
- `static/js/builder_modular/builder-layers.js`
- `static/js/builder_modular/builder-assets.js`
- `static/js/builder_modular/builder-components.js`
- `static/js/builder_modular/builder-selection.js`
- `static/js/builder_modular/builder-dragdrop.js`
- `static/js/builder_modular/builder-canvas.js`
- `static/js/builder_modular/builder-inspector.js`
- `static/js/builder_modular/builder-toolbar.js`
- `static/js/builder_modular/builder-history.js`
- `static/js/builder_modular/builder-preview.js`

New stylesheet:

- `static/css/admin_website_builder_modular.css`

Current implementation status:

- The modular builder can render a separated shell, page navigator, layers panel, assets panel, components panel, canvas workspace, preview frame, selection toolbar, inspector, and bottom status bar.
- The modular JavaScript architecture uses one shared store and does not duplicate backend persistence.
- The modular implementation is prepared to consume the existing builder bootstrap JSON and existing Flask APIs.
- The production builder remains the source of truth until the modular version reaches feature parity and is verified.
