import { createBuilderCore } from "./builder-core.js";
import { createCanvasModule } from "./builder-canvas.js";
import { createComponentsModule } from "./builder-components.js";
import { createAssetsModule } from "./builder-assets.js";
import { createDragDropModule } from "./builder-dragdrop.js";
import { createHistoryModule } from "./builder-history.js";
import { createInspectorModule } from "./builder-inspector.js";
import { createLayersModule } from "./builder-layers.js";
import { createPagesModule } from "./builder-pages.js";
import { createPreviewModule } from "./builder-preview.js";
import { createSelectionModule } from "./builder-selection.js";
import { createSidebarModule } from "./builder-sidebar.js";
import { createToolbarModule } from "./builder-toolbar.js";

var root = document.querySelector('[data-builder-app][data-builder-architecture="modular"]');

if (root) {
  createBuilderCore(root)
    .register(createSidebarModule)
    .register(createPagesModule)
    .register(createLayersModule)
    .register(createAssetsModule)
    .register(createComponentsModule)
    .register(createSelectionModule)
    .register(createDragDropModule)
    .register(createCanvasModule)
    .register(createInspectorModule)
    .register(createHistoryModule)
    .register(createToolbarModule)
    .register(createPreviewModule)
    .mount();
}
