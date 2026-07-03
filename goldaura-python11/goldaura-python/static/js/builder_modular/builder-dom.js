function query(root, selector) {
  return root.querySelector(selector);
}

function queryAll(root, selector) {
  return Array.prototype.slice.call(root.querySelectorAll(selector));
}

export function mapBuilderDom(root) {
  return {
    root: root,
    shell: query(root, "[data-builder-shell]"),
    previewViewport: query(root, "[data-builder-preview-viewport]"),
    previewAddress: query(root, "[data-builder-preview-address]"),
    previewFrame: query(root, "[data-builder-preview-frame]"),
    previewDevice: query(root, "[data-builder-preview-device]"),
    previewDeviceLabel: query(root, "[data-builder-preview-device-label]"),
    previewSurface: query(root, "[data-builder-preview-surface]"),
    previewOverlay: query(root, "[data-builder-preview-overlay]"),
    previewLink: query(root, "[data-builder-preview-link]"),
    dropIndicator: query(root, "[data-builder-drop-indicator]"),
    pageList: query(root, "[data-builder-page-list]"),
    pageSelect: query(root, "[data-builder-page-select]"),
    layerList: query(root, "[data-builder-layer-list]"),
    assetList: query(root, "[data-builder-asset-list]"),
    assetUpload: query(root, "[data-builder-asset-upload]"),
    assetSearch: query(root, "[data-builder-asset-search]"),
    componentList: query(root, "[data-builder-component-list]"),
    componentSearch: query(root, "[data-builder-component-search]"),
    componentCategories: query(root, "[data-builder-component-categories]"),
    selectionToolbar: query(root, "[data-builder-selection-toolbar]"),
    selectedLabel: query(root, "[data-builder-selected-label]"),
    selectedComponent: query(root, "[data-builder-selected-component]"),
    inspectorDevice: query(root, "[data-builder-inspector-device]"),
    inspectorTabs: queryAll(root, "[data-builder-inspector-tab]"),
    inspectorAccordions: queryAll(root, "[data-builder-inspector-accordion]"),
    contentControls: query(root, "[data-builder-content-controls]"),
    styleControls: query(root, "[data-builder-style-controls]"),
    spacingControls: query(root, "[data-builder-spacing-controls]"),
    visibilityControls: query(root, "[data-builder-visibility-controls]"),
    advancedControls: query(root, "[data-builder-advanced-properties]"),
    feedback: query(root, "[data-builder-feedback]"),
    feedbackDisplay: query(root, "[data-builder-feedback-display]"),
    selectionChip: query(root, "[data-builder-selection-chip] span"),
    selectionStatus: query(root, "[data-builder-selection-status] span"),
    selectionStatusDisplay: query(root, "[data-builder-selection-status-display]"),
    layerSummary: query(root, "[data-builder-layer-summary]"),
    assetSummary: query(root, "[data-builder-asset-summary]"),
    assetFilterButtons: queryAll(root, "[data-builder-asset-filter]"),
    assetFilterCounts: queryAll(root, "[data-builder-asset-filter-count]"),
    zoomButtons: queryAll(root, "[data-builder-zoom-value]"),
    deviceButtons: queryAll(root, "[data-builder-device]"),
    historyTimeline: query(root, "[data-builder-history-timeline]"),
    historyCount: query(root, "[data-builder-history-count]"),
    undoButton: query(root, "[data-builder-undo]"),
    redoButton: query(root, "[data-builder-redo]"),
    saveButton: query(root, "[data-builder-save]"),
    publishButton: query(root, "[data-builder-publish]"),
    resizers: queryAll(root, "[data-builder-resizer]"),
    dragGhost: document.querySelector("[data-builder-drag-ghost]"),
  };
}
