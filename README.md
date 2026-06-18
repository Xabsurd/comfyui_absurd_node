# ComfyUI Absurd Node

A small ComfyUI custom node pack with utility nodes for image workflows.

## Nodes

### Smart Resolution Calculator

Calculates a width and height from a target base resolution, aspect ratio, and alignment step.

Inputs:

- `base_resolution`: target pixel area preset, such as `1024x1024 (SDXL)`
- `aspect_ratio`: built-in aspect ratio preset or `Custom`
- `ratio_width`: custom ratio width, editable only when `aspect_ratio` is `Custom`
- `ratio_height`: custom ratio height, editable only when `aspect_ratio` is `Custom`
- `swap_dimensions`: swaps the custom ratio dimensions when `aspect_ratio` is `Custom`
- `alignment`: rounds dimensions to the nearest multiple of `8`, `16`, `32`, or `64`

Outputs:

- `width`
- `height`

### Directory Image Slice Loader

Loads a slice of images from a directory and returns each image with useful metadata.

Inputs:

- `directory`: image directory path
- `start_index`: zero-based index to start reading from, after sorting by filename
- `count`: number of images to read

Outputs:

- `images`: ComfyUI `IMAGE` list
- `filenames`: filenames with extensions
- `stems`: filenames without extensions
- `indices`: source indices in the sorted directory list
- `widths`: image widths
- `heights`: image heights
- `total_count`: total supported images found in the directory

Supported extensions: `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.gif`, `.tif`, `.tiff`, `.avif`.

## Installation

Clone this repository into your ComfyUI `custom_nodes` directory:

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/<owner>/comfyui_absurd_node.git
```

Restart ComfyUI. The nodes appear under `utils/image`.

## Development

The node package is intentionally simple:

```text
comfyui_absurd_node/
├── __init__.py
└── js/
    └── smart_resolution_calculator.js
```

Run a syntax check for the Python entrypoint:

```bash
python3 -m py_compile __init__.py
```

## License

MIT License. See [LICENSE](LICENSE).
