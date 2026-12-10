from .__registry__ import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

import math
import torch

# NOTE: AI USE DISCLOSURE:
# This node was AI generated
class ImageSplitToBatch:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "pieces": ("INT", {
                    "default": 4,
                    "min": 1,
                    "step": 1,
                }),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("images",)
    FUNCTION = "split"
    CATEGORY = "image/batch"

    def split(self, image, pieces):
        # ComfyUI IMAGE tensors are shaped [B, H, W, C].
        if image.ndim != 4:
            raise ValueError("Expected an IMAGE tensor shaped [B, H, W, C].")
        if image.shape[0] != 1:
            raise ValueError("This node expects one input image (batch size 1).")
        if pieces < 1:
            raise ValueError("'pieces' must be at least 1.")

        _, height, width, _ = image.shape

        if pieces == 1:
            return (image,)

        if pieces == 2:
            # Split across the longest dimension.
            if width >= height:
                rows, cols = 1, 2
            else:
                rows, cols = 2, 1
        elif pieces == 4:
            rows, cols = 2, 2
        elif pieces % 4 == 0:
            # Choose a factor grid with tile proportions closest to square.
            candidates = [
                (r, pieces // r)
                for r in range(1, int(math.sqrt(pieces)) + 1)
                if pieces % r == 0
            ]
            rows, cols = min(
                candidates,
                key=lambda rc: abs(
                    math.log((width / rc[1]) / (height / rc[0]))
                ),
            )

            if height > width:
                rows, cols = cols, rows
        else:
            raise ValueError(
                "'pieces' must be 1, 2, 4, or a multiple of 4."
            )

        y_edges = [i * height // rows for i in range(rows + 1)]
        x_edges = [i * width // cols for i in range(cols + 1)]

        tiles = [
            image[:, y_edges[r]:y_edges[r + 1], x_edges[c]:x_edges[c + 1], :]
            for r in range(rows)
            for c in range(cols)
        ]

        # Pad to a shared size, as required for a single batched IMAGE tensor.
        max_h = max(tile.shape[1] for tile in tiles)
        max_w = max(tile.shape[2] for tile in tiles)
        batch = image.new_zeros((pieces, max_h, max_w, image.shape[3]))

        for i, tile in enumerate(tiles):
            h, w = tile.shape[1:3]
            batch[i, :h, :w, :] = tile[0]

        return (batch,)


NODE_CLASS_MAPPINGS.update({"ImageSplitToBatch": ImageSplitToBatch})
NODE_DISPLAY_NAME_MAPPINGS.update({"ImageSplitToBatch": "Image Split to Batch"})
