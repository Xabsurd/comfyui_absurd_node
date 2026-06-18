import { app } from "../../scripts/app.js";

const CUSTOM_RATIO = "Custom";
const RATIO_PRESETS = {
    "1:1 (Square)": [1, 1],
    "4:3 (Landscape)": [4, 3],
    "3:4 (Portrait)": [3, 4],
    "3:2 (Landscape)": [3, 2],
    "2:3 (Portrait)": [2, 3],
    "16:9 (Landscape)": [16, 9],
    "9:16 (Portrait)": [9, 16],
    "21:9 (Wide)": [21, 9],
    "9:21 (Tall)": [9, 21],
};
const LOCKED_WIDGETS = ["ratio_width", "ratio_height", "swap_dimensions"];

function widgetByName(node, name) {
    return node.widgets?.find((widget) => widget.name === name);
}

function setWidgetDomDisabled(widget, disabled) {
    for (const key of ["inputEl", "element"]) {
        const element = widget?.[key];
        if (!element) {
            continue;
        }

        if ("disabled" in element) {
            element.disabled = disabled;
        }
        if ("readOnly" in element) {
            element.readOnly = disabled;
        }

        element.querySelectorAll?.("input, select, textarea, button").forEach((child) => {
            child.disabled = disabled;
            if ("readOnly" in child) {
                child.readOnly = disabled;
            }
        });
    }
}

function setWidgetDisabled(widget, disabled, lockedValue = widget?.value) {
    if (!widget) {
        return;
    }

    widget.disabled = disabled;
    widget.readOnly = disabled;
    widget.options ??= {};
    widget.options.disabled = disabled;
    widget.__absurdDisabled = disabled;
    widget.__absurdLockedValue = lockedValue;
    setWidgetDomDisabled(widget, disabled);
}

function setWidgetValue(widget, value) {
    if (widget && widget.value !== value) {
        widget.value = value;
    }
}

function rememberCustomRatioValues(node) {
    node.__absurdCustomRatioValues = {
        ratio_width: widgetByName(node, "ratio_width")?.value,
        ratio_height: widgetByName(node, "ratio_height")?.value,
        swap_dimensions: widgetByName(node, "swap_dimensions")?.value,
    };
}

function restoreCustomRatioValues(node) {
    const values = node.__absurdCustomRatioValues;
    if (!values) {
        return;
    }

    setWidgetValue(widgetByName(node, "ratio_width"), values.ratio_width);
    setWidgetValue(widgetByName(node, "ratio_height"), values.ratio_height);
    setWidgetValue(widgetByName(node, "swap_dimensions"), values.swap_dimensions);
}

function updateRatioWidgets(node, previousAspectRatio = null) {
    const aspectRatioWidget = widgetByName(node, "aspect_ratio");
    const aspectRatio = aspectRatioWidget?.value;
    const useCustomRatio = aspectRatio === CUSTOM_RATIO;

    if (previousAspectRatio === CUSTOM_RATIO && !useCustomRatio) {
        rememberCustomRatioValues(node);
    }

    if (useCustomRatio) {
        restoreCustomRatioValues(node);
        for (const name of LOCKED_WIDGETS) {
            setWidgetDisabled(widgetByName(node, name), false);
        }
        return;
    }

    const preset = RATIO_PRESETS[aspectRatio];
    if (preset) {
        setWidgetValue(widgetByName(node, "ratio_width"), preset[0]);
        setWidgetValue(widgetByName(node, "ratio_height"), preset[1]);
        setWidgetValue(widgetByName(node, "swap_dimensions"), false);
    }

    for (const name of LOCKED_WIDGETS) {
        const widget = widgetByName(node, name);
        setWidgetDisabled(widget, true, widget?.value);
    }
}

function hookLockedWidget(widget) {
    if (!widget || widget.__absurdLockHooked) {
        return;
    }

    const originalCallback = widget.callback;
    widget.callback = function (...args) {
        if (widget.__absurdDisabled) {
            widget.value = widget.__absurdLockedValue;
            return undefined;
        }
        return originalCallback?.apply(this, args);
    };
    widget.__absurdLockHooked = true;
}

function setupRatioWidgetVisibility(node) {
    for (const name of LOCKED_WIDGETS) {
        hookLockedWidget(widgetByName(node, name));
    }

    const aspectRatioWidget = widgetByName(node, "aspect_ratio");
    if (!aspectRatioWidget) {
        return;
    }

    if (!aspectRatioWidget.__absurdVisibilityHooked) {
        const originalCallback = aspectRatioWidget.callback;
        aspectRatioWidget.callback = function (...args) {
            const previousAspectRatio = aspectRatioWidget.__absurdLastValue ?? aspectRatioWidget.value;
            const result = originalCallback?.apply(this, args);
            updateRatioWidgets(node, previousAspectRatio);
            aspectRatioWidget.__absurdLastValue = aspectRatioWidget.value;
            return result;
        };
        aspectRatioWidget.__absurdVisibilityHooked = true;
    }

    updateRatioWidgets(node);
    aspectRatioWidget.__absurdLastValue = aspectRatioWidget.value;
}

app.registerExtension({
    name: "absurd.smartResolutionCalculator",
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SmartResolutionCalculator") {
            return;
        }

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function (...args) {
            const result = onNodeCreated?.apply(this, args);
            setupRatioWidgetVisibility(this);
            return result;
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function (...args) {
            const result = onConfigure?.apply(this, args);
            setupRatioWidgetVisibility(this);
            return result;
        };
    },
});
